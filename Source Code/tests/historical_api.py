"""Unpublished v5 endpoints to replay historical business-rule tests only."""
from fastapi import FastAPI, Depends
import app

archive=FastAPI(routes=list(app.app.routes),middleware=list(app.app.user_middleware),
                exception_handlers=dict(app.app.exception_handlers))

@archive.post('/api/interview')
def interview_v5(b:app.Interview,u=Depends(app.actor)):
    return app.conduct(b,u,legacy=True)

@archive.post('/api/chat')
def chat_v5(b:app.Chat,u=Depends(app.actor)):
    return app.chat(b,u,legacy=True)
