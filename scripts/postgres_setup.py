"""Create an isolated loopback PostgreSQL 18 sandbox. Run while the app is stopped."""
from pathlib import Path
from contextlib import closing
import os,sys,secrets,json,subprocess,sqlite3,socket
import settings
from database import db_backend
import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo

def provision():
    private=settings.PRIVATE
    root=private/'pgdata'
    pending=private/'pg-pending.json'
    if (private/'postgres.json').exists():raise RuntimeError('PostgreSQL đã cấu hình.')
    if pending.exists():
        cfg=json.loads(pending.read_text(encoding='utf8'))
        db_backend.ensure_running(cfg)
        return cfg
    if root.exists():raise RuntimeError('Đã tồn tại pgdata, không ghi đè.')
    if os.name!='nt':raise RuntimeError('Use Windows/PostgreSQL 18, or supply your own empty database.')
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        port=s.getsockname()[1]
    seed=private/'.pgseed'
    admin=secrets.token_urlsafe(40)
    password=secrets.token_urlsafe(40)
    path=Path(os.environ['ProgramFiles'])/'PostgreSQL'/'18'/'bin'/'initdb.exe'
    with seed.open('x',encoding='utf8') as stream:stream.write(admin+'\n')
    try:
        subprocess.run([str(path),'-D',str(root),'-U','df_admin','--encoding=UTF8','--locale=C','--auth=scram-sha-256','--pwfile='+str(seed)],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    finally:seed.unlink(missing_ok=True)
    with (root/'postgresql.conf').open('a',encoding='utf8') as file:
        file.write("\nlisten_addresses = '127.0.0.1'\nport = %d\nshared_buffers = '32MB'\nmax_connections = 28\nlog_min_error_statement = panic\n"%port)
    with (private/'pg-management.json').open('x',encoding='utf8') as fp:
        json.dump(dict(port=port,user='df_admin',password=admin),fp)
    db_backend.ensure_running({'local':True})
    params=dict(host='127.0.0.1',port=port,connect_timeout=8)
    with psycopg.connect(**params,user='df_admin',password=admin,dbname='postgres',autocommit=True) as conn:
        conn.execute(sql.SQL('CREATE ROLE de_fuste LOGIN PASSWORD {}').format(sql.Literal(password)))
        conn.execute('CREATE DATABASE de_fuste OWNER de_fuste')
    cfg={'local':True,'dsn':make_conninfo(**params,dbname='de_fuste',user='de_fuste',password=password)}
    with pending.open('x',encoding='utf8') as fp:json.dump(cfg,fp)
    return cfg

def activate(cfg):
    from database import store
    counts={}
    with psycopg.connect(cfg['dsn']) as conn:
        if conn.execute("SELECT to_regclass('public.states')").fetchone()[0]:
            raise RuntimeError('Database already initialized. Refusing to overwrite.')
        db=db_backend.Pg(conn)
        db.executescript(store.SCHEMA)
        if settings.DB.exists():
            with closing(sqlite3.connect(settings.DB.as_uri()+'?mode=ro',uri=True)) as old:
                old.execute('BEGIN')
                for name in ('users','sessions','states','events','fingerprints','calls'):
                    rows=old.execute('SELECT * FROM '+name).fetchall()
                    if rows:db.executemany('INSERT INTO '+name+' VALUES ('+','.join('?' for _ in rows[0])+')',rows)
                    count=db.execute('SELECT count(*) FROM '+name).fetchone()[0]
                    if count!=len(rows):raise ValueError('Row count mismatch')
                    counts[name]=count
                    if name in ('events','calls') and count:
                        conn.execute("SELECT setval(pg_get_serial_sequence(%s,'seq'),(SELECT max(seq) FROM "+name+"))",(name,))
                if dict(old.execute('SELECT id,body FROM states'))!=dict(conn.execute('SELECT id,body FROM states')):
                    raise ValueError('State mismatch')
    pending=settings.PRIVATE/'pg-pending.json'
    pending.rename(settings.PRIVATE/'postgres.json')
    db_backend._config.cache_clear()
    print('PostgreSQL ready. Verified counts',counts)

if __name__=='__main__':
    cfg=provision()
    if '--prepare' in sys.argv:print('Prepared isolated PostgreSQL')
    else:activate(cfg)
