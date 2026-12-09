"""Run from repository root: python -m uvicorn agent.api:app --host 127.0.0.1 --port 8000."""
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
from dotenv import load_dotenv
from fastapi import FastAPI,HTTPException,Request
from fastapi.responses import FileResponse
from pydantic import BaseModel,Field
from agent.service import Agent

load_dotenv(Path(__file__).resolve().parents[1]/'.env',override=False)
@asynccontextmanager
async def lifespan(app):
    app.state.agent=Agent()
    try: yield
    finally: app.state.agent.close()
app=FastAPI(title='SupplementsRx AI',lifespan=lifespan)
class Turn(BaseModel):
    role:Literal['user','assistant']
    content:str=Field(min_length=1,max_length=3000)
class Query(BaseModel):
    query:str=Field(min_length=1,max_length=2000)
    mode:Literal['bm25','dense','hybrid']|None=None
    k:int=Field(default=10,ge=1,le=20)
    rerank:bool|None=None
class Chat(BaseModel):
    message:str=Field(min_length=1,max_length=2000)
    history:list[Turn]=Field(default_factory=list,max_length=12)
    mode:Literal['bm25','dense','hybrid']|None=None
    k:int=Field(default=10,ge=1,le=20)
@app.get('/')
def ui(): return FileResponse(Path(__file__).resolve().parents[1]/'webui/index.html')
@app.get('/health')
def health(request:Request):
    a=request.app.state.agent
    return {'status':'ready','retrieval_backend':a.search.mode,'graph_backend':a.graph.mode}
@app.post('/search')
def search(body:Query,request:Request):
    try: return {'results':request.app.state.agent.retrieve(body.query,body.mode,body.k,body.rerank)}
    except ValueError as e: raise HTTPException(400,str(e)) from e
    except Exception as e: raise HTTPException(503,'Retrieval unavailable') from e
@app.post('/chat')
def chat(body:Chat,request:Request):
    try: return request.app.state.agent.chat(body.message,[t.model_dump() for t in body.history],body.mode,body.k)
    except ValueError as e: raise HTTPException(400,str(e)) from e
    except Exception as e: raise HTTPException(503,'Evidence service unavailable; no medical answer generated') from e
