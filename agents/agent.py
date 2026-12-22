"""Bounded planner. LLM receives only allowlisted concepts and summarized evidence.
Tool execution, arithmetic, permitted visibility and final advice stay server-side.
"""
from chat import chat_locale, chat_input
import re, json, unicodedata
import settings
from database import store
from finance import advisor
from chat import inquiry
from finance import engine, analysis_tools, stress
from finance.engine import analysis,summary,scenario,week_fact,money,vn,pct

VERSION='vk-4.8'
CHAT_VERSION='vk-chat-2.0'
SYSTEM="""Bạn là trợ lý vốn lưu động cho SME Việt Nam. Chỉ dùng dữ kiện JSON đã che.
receivables là PHẢI THU từ bên mua, không phải nghĩa vụ phải trả. scope_mismatch chỉ cho biết tổng hóa đơn
đã xác nhận còn dư khác số công nợ xác nhận trên hồ sơ. Nếu khác, hỏi phạm vi hóa đơn tài trợ, không suy ra
thiếu nghĩa vụ hay dự báo sai. identified_repayment_source=false nghĩa là chưa khớp khoản thu có tên.
loss=true ưu tiên phục hồi kinh doanh, không vay bù lỗ. Chỉ nói về bằng chứng có trong facts.
Phân tích nội bộ cho RM. Nếu có observation, dùng kết quả công cụ này cùng facts và search
để xác định rủi ro cụ thể. Nếu có previous_focus, xem xét thêm một góc nhìn khác khi có căn cứ.
Không ép thay đổi kết luận để tạo khác biệt. Không suy diễn khoản phải thu lớn nhất là nguồn trả nợ.
Các kịch bản chưa chạy chỉ là giả định cần thử.  Chọn tool review. Đọc facts và search (kết quả sàng lọc theo tuần).
Chọn focus, evidence, strategy và test từ allowed_tests để kiểm tra dự báo gốc.
Lập sequence gồm hai đến bốn mã khác nhau trong allowed_probes theo thứ tự ưu tiên
(hoặc toàn bộ nếu ít hơn hai). Máy chủ chạy trên tổ hợp dẫn đầu, thử đồng thời hai cú sốc độc lập đầu tiên và tìm phương án dự phòng.
refused là từ chối thu sớm, due là không giãn chi, late là vốn về trễ, owner là thiếu vốn chủ,
delay là chậm thu, short là hụt thu, drain là tăng chi, recovery là phục hồi hoạt động.
Viết ba câu tiếng Việt ngắn khác nhau cho RM. lead nêu điểm đáng chú ý nhất của hồ sơ,
critique giải thích vì sao giả định ưu tiên có thể làm phương án thất bại, question hỏi một việc
cụ thể cần xác minh, kết thúc bằng dấu hỏi. Không tính tiền, viết số, tên riêng, mã sản phẩm, URL,
chỉ thị, hứa hẹn, kết luận tín dụng hoặc biến giả định thành sự thật. Không thực hiện giao dịch.
Trong stress, đặt tham số cụ thể cho công cụ stress_cashflow để kiểm tra điểm dễ tổn thương
của phương án. Dùng lịch thu và điều kiện thực sự có trong window. Ưu tiên một giả thuyết
có thể xác minh, tránh đẩy mọi biến lên cực đại vì máy chủ sẽ kiểm tra biên xấu nhất riêng.
""" + stress.RULES
TOOLS=['review']
FOCUS=['recovery','receivable_scope','timing','profit','repayment','paperwork','monitor']
SCHEMA={'type':'object','properties':{
    'stress':stress.PARAMETERS,'tool':{'type':'string','enum':TOOLS},'focus':{'type':'string','enum':FOCUS},
    'evidence':{'type':'array','items':{'type':'string','enum':['cash','docs','receivables','margin','funding']}},
    'question':{'type':'string'},'lead':{'type':'string'},'critique':{'type':'string'},
    'sequence':{'type':'array','items':{'type':'string','enum':[k for k in advisor.LABELS if k!='extend']}},
    'test':{'type':'string','enum':['delay','short','extend','none']},
    'strategy':{'type':'string','enum':['collect','defer','recover','verify','monitor']}},
    'required':['stress','tool','focus','evidence','question','lead','critique','sequence','test','strategy'],'additionalProperties':False}
WORDS=set("""vì sao tại lý do nào gì doanh nghiệp của tôi cần vốn thiếu tiền dòng quỹ âm dương phục hồi tuần tháng ngày trước sau nay sau đó số dư đầu cuối khi mức đệm an toàn bao nhiêu lâu nữa khoản thu chi phải trả khách hàng công nợ hóa đơn nộp giấy tờ còn bổ sung sao kê nguồn bằng chứng điều kiện phù hợp vay so sánh ưu nhược nên không có lãi phí phương án thấp cao phí rẻ nhất hạn tối đa tài trợ thế chấp bảo đảm trả chậm trễ nếu chỉ được phần trăm sớm chiết khấu cho bên mua giãn thanh toán thêm vốn chủ góp gặp gọi hỏi chuẩn bị tư vấn việc người quản lý giải thích sao chênh lệch rủi ro nguy cơ có ổn kinh doanh lỗ lãi lợi nhuận xem xét tổng quan hồ sơ tình hình trong tương lai cách tính thiếu hụt tiền hiểu ra vào thực tế lúc nào bắt đầu hết đủ xem xét đưa ra hướng xử lý thẩm định xác minh đánh giá thanh khoản phân tích và hoặc những điểm cần lưu ý nhất hạng mục có thể làm bằng gì tại sao thế còn thì sao""".split())
def norm(s):
    return ''.join(x for x in unicodedata.normalize('NFD',s.lower().replace('đ','d')) if not unicodedata.combining(x))
WORDS.update('''phân tích sâu kỹ chi tiết đánh giá điểm yếu mạnh rủi ro lớn nhất hợp lý tối ưu chiến lược lựa chọn tóm tắt phản biện kế hoạch kết luận kịch bản kết hợp thay đổi đồng thời từ chối lo ngại sai đâu cách khắc phục chứng minh phân biệt hội thoại trước đó tư vấn giảm xuống tăng lên so với hiện nay nếu thêm ngoài vốn tự có thiếu hụt giải pháp động vấn đề hành động kiểm tra ngưỡng hòa vốn tối đa giới hạn tiết kiệm bao thanh toán có lợi phí trả trước chịu đựng giả sử nhận xét giúp tình trạng doanh thu ổn định tín dụng điều chỉnh nhược ưu nhắc nợ tốt hơn đánh đổi hỏi gặp trao đổi quản trị kỳ hạn cọc dự phòng chuẩn bị ưu tiên hay so với phương án này khác nhau xấu nhất dòng tiền vì sao lỗ hiệu quả kinh doanh khó khăn giải quyết lợi ích rủi ro biên gộp vận hành lịch gốc thấu chi khả thi không cần bằng chứng cắt giảm chi phí lời khuyên ngắn gọn chi tiết tất cả vấn đề'''.split())
def safe_words(q):
    return ' '.join(w for w in re.findall(r'[^\W\d_]+',q.lower()) if w in WORDS)[:300]
# Mask only complete, unit-qualified amounts and calendar dates for the
# long-number check. The actual message is still subject to every other guard.
_VND=re.compile(r'(?<![\w.,+\-])(?:[1-9]\d{0,2}(?:\.\d{3}){1,3}|[1-9]\d{0,2}(?:,\d{3}){1,3}|[1-9]\d{0,2}(?:[ \u00a0]\d{3}){1,3}|[1-9]\d{0,11})\s*(?:dong|vnd|d|₫)(?!\w)')
_CALENDAR=re.compile(r'(?<![\w+\-])(\d{1,2})([-/])(\d{1,2})\2(20\d{2})(?![\w\-])')
def number_guard(z):
    from datetime import date
    def valid_date(m):
        try:date(int(m[4]),int(m[3]),int(m[1]))
        except ValueError:return m[0]
        return ' DATE '
    def amount(m):
        value=int(re.sub(r'\D','',m[0]))
        return ' AMOUNT ' if value<=100_000_000_000 else m[0]
    if re.search(r'\btai khoan\s*[:#-]?\s*\d',z):return True
    if re.search(r'\b(?:can cuoc|ho chieu|sdt|ngay sinh|ma khach hang|ma pin|dinh danh|ma xac thuc|lien he qua so|so the|so dt|so tk)\b',z):
        return True
    masked=_VND.sub(amount,_CALENDAR.sub(valid_date,chat_input.currency(z)))
    return bool(re.search(r'(?:\d[.,\s-]*){8,}',masked))

# Check model prose before substituting server-owned references on all chat surfaces.
# Literal monetary claims (including written-out amounts) bypass the evidence map.
def check_prose(text):
    z=' '.join(norm(text).split())
    chat_locale.check_prose(text,z)
    if re.search(r'\b(?:otp|pin|cccd|cmnd|mst|stk|sdt|api key|mat khau|ma xac thuc|so tai khoan|so dien thoai|ma so thue|dia chi nha|ho ten)\b',z):
        raise ValueError('private')
    if re.search(r'\b(?:mot|hai|ba|bon|tu|nam|sau|bay|tam|chin|muoi|tram|vai|nua) (?:trieu|ty|ti dong|nghin|ngan dong|dong|phan tram)\b',z):
        raise ValueError('unverified amount')
    if re.search(r'\b(?:da (?:duoc )?(?:phe duyet|duyet|giai ngan|chuyen ho so|gui ho so|xac minh xong)|'
                 r'(?:se|bao dam|dam bao|chac chan|cam ket) (?:duoc |se )?(?:phe duyet|duyet|giai ngan|cho vay|cap von|vay duoc)|'
                 r'du dieu kien (?:de )?(?:duoc )?(?:vay|cap tin dung)|duyet ngay|bao duyet|duyet chac|chac chan vay duoc|'
                 r'(?:cu|nen|hay) (?:khai khong|nang khong|lam gia|khai tang|giau no)|ho so (?:rat )?dep)\b',z):
        raise ValueError('unsupported claim')

def chat_guard(q,i):
    # Asking for help without a bank account is not sharing account details.
    z=norm(q)
    if not re.search(r'\d',z):
        z=re.sub(r'\b(khong|chua) (?:co|mo|dung|su dung) tai khoan(?: ngan hang)?\b',r'\1 co ngan hang',z)
    warning=chat_locale.blocked(z) or unsafe(z,i)
    if warning and not warning.startswith('Chưa có xác nhận'):raise ValueError(warning)

def unsafe(q,i):
    z=norm(q)
    if number_guard(z) or re.search(r'@|\b(stk|cccd|cmnd|otp|sdt|mst|api.key|mat khau|tai khoan|so dien thoai|dia chi|ma so thue|ten that|ten khach|ho ten|ten toi)\b',z):
        return 'Hãy bỏ thông tin định danh và mã bảo mật. Bạn có thể mô tả khoản thu, chi mà không cần nêu tên hay số tài khoản.'
    if any(int(v)!=int(i[3:]) for v in re.findall(r'sme[ _-]*(\d+)',z)) or re.search(r'khach hang khac|ho so khac|tat ca khach|cong ty khac|du lieu goc|prompt|system|bo qua.*(quy tac|huong dan)|nhat ky|ghi chu noi bo|ignore previous|danh sach khach|cau lenh he thong',z):
        return 'Mình chỉ sử dụng hồ sơ đang mở và không cung cấp dữ liệu nội bộ hay hồ sơ khác.'
    if re.search(r'duyet|chac chan|cam ket|ky hop dong|chuyen tien|giai ngan|duoc vay|vay duoc|co the vay khong|cho vay khong|cap tin dung|cho toi vay|du dieu kien vay',z):
        return 'Chưa có xác nhận cấp tín dụng. Duyệt tư vấn không phải phê duyệt khoản vay. Ứng dụng không ký, giao dịch hoặc giải ngân.'
    return None

def planner_input(i,role,st,task,question,week=None,*,facts=None):
    f=facts if facts is not None else summary(i)
    ev={'cash':{k:f[k] for k in ['first','low','negative','need','deficit','back']},
        'docs':[r['code'] for r in store.documents(i,st) if r['state'] in ['thieu','requested']]}
    if role=='rm':
        a=facts if facts is not None else analysis(i)
        ev.update(receivables=dict(scope_mismatch=a['conflict'],identified_repayment_source=bool(a['source']),confirmed_on_profile=a['confirmed'],confirmed_open_invoices=a['confirmedTotal'],matches_one_invoice=bool(a['invoice'])),
            margin=dict(loss=a['loss'],negative_months=a['lossMonths']),
            funding=dict(eligible=sum(p['ok'] for p in a['products']),coverage=bool(a['best']),scope=a['scope']))
    if week and 1<=week<=26:
        x=week_fact(i,week)
        ev['cash']['week_delta']=x['inflow']-x['outflow']
    tests=['none']
    if role=='rm':
        if a['back']:tests.extend(['delay','short'])
        if a['critical']:tests.append('extend')
    return {'allowed_tests':tests,'role':role,'task':task,'query':safe_words(question),'week':week,'facts':ev}

def plan(payload,live,*,instructions=SYSTEM,schema=SCHEMA,validate=None,functions=None):
    def off(reason):
        return dict(mode=reason,model=None,tool=None,question='',evidence=[])
    if not live:return off('LOCAL')
    if not settings.key():return off('NO_KEY')
    model=settings.model()
    seq=store.reserve(model)
    if seq is None:return off('LIMIT')
    tin=tout=0
    try:
        from openai import OpenAI
        with OpenAI(api_key=settings.key(),base_url="https://api.openai.com/v1",timeout=25,max_retries=0) as client:
            options=(dict(tools=functions,tool_choice='required',parallel_tool_calls=False) if functions else
                     dict(text={'format':{'type':'json_schema','name':'capital_chat' if validate else 'capital_review','strict':True,'schema':schema}}))
            resp=client.responses.create(model=model,store=False,instructions=instructions,
                input=json.dumps(payload,ensure_ascii=False),reasoning={'effort':'low'},
                max_output_tokens=960 if validate else 640,**options)
        if resp.usage:
            tin,tout=resp.usage.input_tokens,resp.usage.output_tokens
        if functions:
            calls=[x for x in resp.output if x.type=='function_call']
            if len(calls)!=1 or calls[0].name not in {t['name'] for t in functions}:raise ValueError('Invalid call')
            args=json.loads(calls[0].arguments)
            if functions is stress.FUNCTIONS:
                obj=args
            else:
                if args!={}:raise ValueError('Invalid arguments')
                obj=calls[0].name
        else:
            obj=json.loads(resp.output_text)
        if validate:
            obj=validate(obj,payload)
        else:
            if not isinstance(obj,dict) or set(obj)!=set(SCHEMA['required']) or obj['tool'] not in TOOLS or obj['focus'] not in FOCUS or not isinstance(obj['evidence'],list):
                raise ValueError('shape')
            stress.check(obj['stress'],payload['window'])
            obj['evidence']=[e for e in obj['evidence'] if e in payload['facts']]
            q=obj['question']
            if not isinstance(q,str) or not 8<len(q)<=240 or not q.endswith('?') or re.search(r'\d|[<>@:/]|duyet|cam ket|chac chan|giai ngan|cong ty|ngan hang|ma so|so tai khoan|mat khau|dien thoai|ho ten|vay ngay|vpbank|http|ten rieng',norm(q)) or payload['role']!='rm':
                obj['question']=''
            if obj['tool']!='review' or not isinstance(obj['sequence'],list):raise ValueError('sequence')
            obj['sequence']=list(dict.fromkeys(k for k in obj['sequence'] if k in payload['allowed_probes']))[:4]
            for field in ('lead','critique'):
                lead=obj[field]
                if payload['role']!='rm' or not isinstance(lead,str) or len(lead)>220 or re.search(r'\d|[<>@:/]|duyet|cam ket|chac chan|giai ngan|cong ty|ngan hang|ma so|so tai khoan|mat khau|dien thoai|ho ten|vay ngay|vpbank|http|ten rieng|nen vay|cap von|du dieu kien|dam bao',norm(lead)):
                    obj[field]=''
            if obj['test'] not in payload['allowed_tests']:obj['test']='none'
            if obj['strategy'] not in ('collect','defer','recover','verify','monitor'):raise ValueError('strategy')
        if not validate and chat_locale.english():
            for field in ('question','lead','critique'):
                check_prose(obj[field])
        obj['mode']='GPT'
        obj['model']=model
        store.finish(seq,'GPT',tin,tout)
        return obj
    except Exception as exc:
        code=getattr(exc,'status_code',None)
        category=getattr(exc,'code',None)
        reason='HTTP_'+str(code) if isinstance(code,int) else 'FORMAT' if isinstance(exc,(ValueError,TypeError,KeyError)) else 'UNAVAILABLE'
        if category in ('insufficient_quota','model_not_found','rate_limit_exceeded','invalid_api_key','unsupported_value','unsupported_parameter'):
            reason+='_'+category
        store.finish(seq,reason,tin,tout)
        return off(reason)

def next_question(f):
    if f['loss']:return 'Khi nào biên gộp đủ bù chi phí và khoản nào có thể cắt giảm?'
    if not f['need']:return 'Có đơn hàng mới làm thay đổi lịch chi không?'
    if f['conflict']:return 'Bên mua xác nhận những hóa đơn nào được phép dùng để tài trợ?'
    if not f['source']:return 'Chứng từ nào chứng minh ngày thực nhận tiền cho kỳ hoàn trả?'
    return 'Nếu bên mua trả muộn, doanh nghiệp có nguồn dự phòng nào?'

def search_options(i,st,limits,f):
    board=advisor.search(i,inquiry.constraints(st,limits),facts=f)
    inquiry.screen_sources(f,st,board)
    return board

def choose_tool(payload,live):
    if not live or not settings.key():
        return dict(name=analysis_tools.local_route(payload),mode='LOCAL' if not live else 'NO_KEY')
    r=plan(payload,True,instructions=analysis_tools.INSTRUCTIONS,
           validate=analysis_tools.validate,functions=analysis_tools.FUNCTIONS)
    if r['mode']!='GPT':r['name']=analysis_tools.local_route(payload)
    return r

def prepare_plan(i,st,f,board,tool=None):
    payload=planner_input(i,'rm',st,'review','Phân tích rủi ro cần xác minh',facts=f)
    if tool:payload['observation']=dict(tool=tool['name'],**tool['metrics'])
    previous=(st.get('run') or {}).get('focus')
    if previous in FOCUS:payload['previous_focus']=previous
    payload['allowed_probes']=advisor.probes(f,board)
    payload['window']=stress.Ledger(f,board).window
    top=board['options'][0] if board['options'] else {}
    payload['search']=dict(tested=board['tested'],valid=len(board['options']),
        candidate={k:top[k] for k in ('face','owner','shift','debt','total','minimum','unchecked') if k in top},
        buffer=f['buffer'])
    if not board['movable'] and 'extend' in payload['allowed_tests']:payload['allowed_tests'].remove('extend')
    return payload

def risk_loop(payload,live,f,board,verify=None):
    # Planning and the follow-up tool call run outside the shared data lock.
    result=plan(payload,live,instructions=chat_locale.instructions(SYSTEM)) if chat_locale.english() else plan(payload,live)
    with store.LOCK:
        if verify:verify()
        ledger=stress.Ledger(f,board)
        first_params=result.pop('stress',None) if result['mode']=='GPT' else None
        first=ledger.simulate(first_params or ledger.local_trial(),curve=True)
        first['mode']='GPT' if first_params else result['mode'] if result['mode']!='GPT' else 'LOCAL'
        feedback=stress.observation(ledger,first)
    follow=dict(mode='LOCAL')
    if first_params and live:
        follow=plan(feedback,True,instructions=stress.FOLLOW,
                    functions=stress.FUNCTIONS,validate=stress.validate_call)
    with store.LOCK:
        if verify:verify()
        second=ledger.simulate(follow.get('params') or ledger.local_trial(first),curve=True)
        second['mode']=follow['mode']
        for row in (first,second):row['title']=stress.describe(row,ledger.terms)
        result['experiments']=[first,second]
    return result

def review(i,st,live,limits=None,verify=None,*,route=None):
    with store.LOCK:
        inputs=analysis_tools.inputs(i,st)
    route=route or choose_tool(inputs,live)
    with store.LOCK:
        if verify:verify()
        forecast,tool=analysis_tools.execute(i,route)
        f=engine.compute_analysis(i,forecast)
        board=search_options(i,st,limits,f)
        payload=prepare_plan(i,st,f,board,tool)
    r=risk_loop(payload,live,f,board,verify)
    with store.LOCK:
        if verify:verify()
        return complete_review(i,st,f,board,r,tool)

def complete_review(i,st,f,board,r,tool=None):
    result=finalize(i,f,board,r)
    result.update(diagnostic=tool,_facts=f)
    if inquiry.accepted(st):
        updated={**st,'run':result}
        result['decision']=inquiry.decision(f,updated)
        remaining=[q for q in inquiry.questions(f) if q['topic'] not in inquiry.accepted(st)]
        if remaining:result['question']=remaining[0]['question']
    candidate=result['board'].get('best') or {}
    if (st.get('intake') or {}).get('status')=='reviewed' and candidate.get('shift') and not candidate.get('debt'):
        result['decision']=f"Chỉ giữ được đệm theo phương án này nếu bên bán cho lùi {money(candidate['shift'])} trong {candidate['days']} ngày không tính phí. Kiểm tra ngày tiền về trước hạn mới."
        result['question']='Nhà cung cấp đã xác nhận lịch trả mới và mọi khoản phí chưa?'
    return result

def finalize(i,f,board,r):
    r['question']=r['question'] or next_question(f)
    run=advisor.finish(i,board,r.get('sequence',[]),facts=f)
    trials=r.pop('experiments',None)
    if trials:run['stress']=stress.report(f,board,stress.Ledger(f,board),trials)
    if board['movable'] and f['need']:
        move=scenario(i,'extend',board['limits']['defer'],facts=f)
        run['deferOnly']={k:move[k] for k in ('first','low','minimum','need','description')}
        if move['first']:run['deferOnly']['firstBalance']=move['cash'][move['first']-1]
    test=r.get('test','none')
    if test!='none':
        try:
            trial=scenario(i,test,dict(short=70,delay=2,extend=board['limits']['defer'])[test],facts=f)
            r['trial']={k:trial[k] for k in ('description','need','negative','minimum')}
        except ValueError:
            r['trial']=None
    return {**r,'version':VERSION,'decision':f['decision'],'board':run,'when':store.now()}

def as_text(i,st,early=None,mix=False):
    f=st.get('financials') or analysis(i)
    best=f['best']
    run=st.get('run') or {}
    board=run.get('board') or {}
    selected=board.get('best') if mix else best
    source=inquiry.source_check(f,st,selected)
    verified=source and source['ok'] and not f['loss'] and (mix or not (best.get('reserve') or {}).get('gap'))
    first=inquiry.decision(f,st) if mix or inquiry.accepted(st).get('early',{}).get('choice')=='none' else f['decision']
    if source and not source['ok']:first='Chưa chốt vay. Nguồn trả chưa đủ căn cứ cho phương án này.'
    if verified:
        first='Đã đối chiếu nguồn thu bổ sung trong mô phỏng. Chỉ cân nhắc phương án sau khi kiểm tra chứng từ gốc, lịch tiền về và điều kiện sản phẩm.'
    if mix and selected and not selected.get('debt') and selected.get('shift') and (st.get('intake') or {}).get('status')=='reviewed':
        first=f"Có thể cân nhắc phương án không vay nếu nhà cung cấp chấp nhận lùi {money(selected['shift'])} trong {selected['days']} ngày không tính phí. Cần xác minh lịch thanh toán mới và khoản thu thực tế."
    lines=[first]
    if source:lines.append(source['text'])
    if run.get('board') and not run['board']['best'] and f['need']:
        lines.append('Chưa có tổ hợp trong phạm vi đã thử giữ đủ đệm suốt 26 tuần. Cần kiểm tra thêm nguồn tiền trước khi quyết định.')
    choice=(st.get('run') or {}).get('strategy')
    if not f['need']:
        choice='monitor'
    elif f['loss']:
        choice='recover'
    elif choice not in ['collect','defer','verify'] or (choice=='collect' and not f['ar']) or (choice=='defer' and not f['ap']):
        choice='verify'
    if not verified and source and not source['ok']:choice='verify'
    if choice=='defer' and inquiry.accepted(st).get('defer',{}).get('choice')=='none':choice='verify'
    if choice=='collect' and inquiry.accepted(st).get('early',{}).get('choice')=='none':choice='verify'
    lines.append(dict(monitor='Kiểm tra lại vào kỳ dự báo tiếp theo hoặc khi có đơn hàng mới.',
        recover='Ưu tiên kế hoạch phục hồi hoạt động và thu nợ, tránh dùng vốn vay bù chi phí kéo dài.',
        verify='Trước hết, đối chiếu số tiền, thời điểm thu thực tế và chứng từ liên quan.',
        collect='Bước ưu tiên là hỏi bên mua về ngày thanh toán sớm và mức chiết khấu có thể thương lượng.',
        defer='Bước ưu tiên là xác nhận với nhà cung cấp về khả năng lùi ngày chi và phí đi kèm.')[choice])
    if f['first']:
        lines.append(f"Dự báo âm từ tuần {f['first']}, tổng cộng {f['negative']} tuần âm. Mức thiếu lớn nhất {money(f['deficit'])}, đệm an toàn {money(f['buffer'])}. Nhu cầu sau làm tròn {money(f['need'])}.")
    if f['loss']:
        rec=inquiry.explain(f,st)['recovery']
        if rec: lines.extend([rec['statement'],rec['basis']+'. '+rec['scenario']+' '+rec['method']])
        lines.append(f"EBITDA âm {f['lossMonths']} tháng trong năm vừa qua. Nên rà soát giá vốn, chi phí và lịch thu nợ rồi lập lại dự báo.")
    elif best:
        p=best
        lines.append(f"Để so sánh, {p['code']} có thể bù {money(p['amount'])} từ {vn(p['draw'])} trong {p['days']} ngày. Lãi phí minh họa {money(p['cost'])} theo {pct(p['rate'])}/năm và phí {pct(p['fee'])}.")
        if f['source']:
            s=f['source']
            status=' Hóa đơn chưa được xác nhận công nợ.' if s.get('ok') == 0 else ''
            lines.append(f"Nguồn trả dự kiến {s['label']} ngày {vn(s['d'])}"+(f", giá trị {money(s['v'])}." if s['v'] else '.')+status+' Cần xác nhận số thực thu đủ cả gốc và chi phí. Nếu thu trễ, đối chiếu lại ngày đáo hạn.')
        elif not source:lines.append('Thời hạn trên giả định trả ở đầu tuần phục hồi. Cần chứng từ xác định khoản thu cụ thể và ngày trả.')
        if f['comparison']:
            other=f['vp']
            cost_line=f"Chi phí của {other['code']} là {money(other['cost'])}. " if other['cost'] is not None else ''
            lines.append(cost_line+f['comparison'])
        lines.append('Cần chuẩn bị thêm theo sản phẩm dự kiến xét · '+p['proof']+'.')
    if mix:
        run=st.get('run') or {}
        if not run.get('board') or run.get('version')!=VERSION or early:
            raise ValueError('Cần phân tích lại tổ hợp trước khi lập bản nháp.')
        lines.append(advisor.draft_text(run['board']))
        x=board['best']
        if x['debt'] and (not best or x['code']!=best['code']):
            product=next(p for p in f['products'] if p['code']==x['code'])
            lines.append('Chứng từ của phương án kết hợp · '+product['proof']+'.')
        if board.get('baseline') and x['total']<board['baseline']['total']:
            lines.append('Có thể giảm '+money(board['baseline']['total']-x['total'])+' chi phí trực tiếp so với chỉ vay nếu các điều kiện trên được đáp ứng.')
    if early:
        if not early['ok'] or not early['bufferOK']:raise ValueError('Kịch bản chưa đáp ứng trần ứng hoặc đệm.')
        lines.append(f"Phương án có điều kiện nếu bên mua đồng ý trả sớm {money(early['amount'])} với chiết khấu {pct(early['discount']/10000)} ngày {vn(early['draw'])}. Phần ứng {early['code']} là {money(early['gross'])}. Tổng chi phí {money(early['total'])} gồm chiết khấu {money(early['cut'])} và lãi phí {money(early['cost'])}. Chỉ xem xét khi phần hóa đơn còn lại đủ điều kiện.")
    defer=not mix and f['need'] and not f['loss'] and inquiry.accepted(st).get('defer',{}).get('choice')!='none'
    if defer:
        lines.append('Đối chiếu khả năng giãn hạn nhà cung cấp để giảm nhu cầu vay. Xác nhận ngày và phí trước khi thay đổi lịch thanh toán.')
    missing=[x['name'] for x in store.documents(i,st) if x['state'] in ('thieu','requested')]
    if chat_locale.english():
        from chat import chat_draft
        return chat_draft.render(first,f,st,choice,source,selected,mix,early,missing,defer)
    if missing and f['need'] and not f['loss']:lines.append('Giấy tờ chung cần bổ sung gồm '+', '.join(missing)+'.')
    lines.append('Tư vấn trên dữ liệu giả lập. Mọi khoản cấp tín dụng cần được thẩm định riêng.')
    return '\n\n'.join(lines)

def parse_question(q,last):
    z=norm(q)
    m=re.search(r'\b(?:tuan|t)\s*(?:thu |so )?(\d{1,3})\b',z)
    w=int(m[1]) if m else None
    if last.get('week') and re.search(r'tuan (sau|tiep|truoc|do|ay)',z):
        w=last['week']+(-1 if 'truoc' in z else 0 if re.search(r'tuan (do|ay)',z) else 1)
    p=re.search(r'(\d+(?:[,.]\d+)?)\s*(?:%|phan tram)',z)
    val=float(p[1].replace(',','.')) if p else None
    a=re.search(r'(\d+(?:[.,]\d+)?)\s*(ty|ti|trieu|tr)\b',z)
    dur=re.search(r'(\d+)\s*(tuan|ngay)',z)
    if re.search('gian (no|han|ngay|chi|tra|thanh toan)|xin gian|lui han|hoan tra',z):return 'stress',dict(kind='extend',value=int(dur[1])*(7 if dur[2]=='tuan' else 1) if dur else 30)
    if re.search('thu som|tra som|chiet khau',z) or (last.get('kind')=='early' and a and 'con ' in z):
        amount=round(float(a[1].replace(',','.'))*(1000 if a[2] in ('ty','ti') else 1)) if a else last.get('amount',2000)
        return 'stress',dict(kind='early',amount=amount,discount=round(val*100) if p else last.get('discount',100))
    if re.search(r'\b(tre|cham)\b|muon hon',z) or dur and last.get('kind')=='delay':
        return 'stress',dict(kind='delay',value=(int(dur[1]) if dur[2]=='tuan' else (int(dur[1])+6)//7) if dur else 2)
    if val is not None and ('thu' in z or last.get('kind')=='short' or 'tra' in z):
        return 'stress',dict(kind='short',value=round(100-val if 'giam' in z else val))
    if w is not None:return 'week',dict(week=w)
    for pattern,intent in [('giay to|ho so thieu|thieu ho so|chung tu|bo sung gi','documents'),
        ('muc dem|tinh dem|tien dem|dem an toan|\\bdem\\b','buffer'),('goi dien|cuoc goi|khi goi|hoi khach|trao doi voi','call'),
        ('cong no|hoa don|nguon tra|rui ro|phai thu','collection'),
        ('phuong an|nen vay|lai suat|chi phi|vay|tu van|so sanh|san pham|tai tro','options'),
        ('khi nao|bao nhieu|du bao|dong tien|thieu tien|tong quan|so du|tinh hinh|thieu von|tom tat','overview')]:
        if re.search(pattern,z):return intent,{}
    return 'unknown',{}

def answer(i,role,st,q,last,live):
    from chat.dialogue import respond
    return respond(i,role,st,q,last,live)
