from datetime import datetime, timedelta, timezone
import os, re
from typing import Optional
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import jwt, JWTError
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr, ConfigDict
from sqlalchemy import create_engine, String, Integer, DateTime, ForeignKey, Text, select, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker, Session
from sqlalchemy.pool import StaticPool

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./careerpilot.db")
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, poolclass=StaticPool if DATABASE_URL in {"sqlite://", "sqlite:///:memory:"} else None)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
JWT_SECRET = os.getenv("JWT_SECRET", "dev-only-change-me")
ALGORITHM = "HS256"
pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

class Base(DeclarativeBase): pass
class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
class Application(Base):
    __tablename__ = "applications"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    company: Mapped[str] = mapped_column(String(160))
    role: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(32), default="Interested", index=True)
    location: Mapped[str] = mapped_column(String(160), default="")
    salary: Mapped[str] = mapped_column(String(80), default="")
    link: Mapped[str] = mapped_column(String(1000), default="")
    notes: Mapped[str] = mapped_column(Text, default="")
    applied_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
class Resume(Base):
    __tablename__ = "resumes"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    filename: Mapped[str] = mapped_column(String(255))
    text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
def db():
    s = SessionLocal()
    try: yield s
    finally: s.close()
def current_user(token: str = Depends(oauth), s: Session = Depends(db)):
    try: uid = int(jwt.decode(token, JWT_SECRET, algorithms=[ALGORITHM])["sub"])
    except (JWTError, ValueError, KeyError): raise HTTPException(401, "Invalid or expired token")
    user = s.get(User, uid)
    if not user: raise HTTPException(401, "Account not found")
    return user
def issue_token(user):
    exp = datetime.now(timezone.utc) + timedelta(minutes=int(os.getenv("JWT_EXPIRE_MINUTES", "1440")))
    return jwt.encode({"sub": str(user.id), "exp": exp}, JWT_SECRET, algorithm=ALGORITHM)
def owned_app(app_id, user, s):
    item = s.scalar(select(Application).where(Application.id == app_id, Application.user_id == user.id))
    if not item: raise HTTPException(404, "Application not found")
    return item

app = FastAPI(title="CareerPilot AI API", version="1.0.0", description="Career search workspace API")
origins = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
class Register(BaseModel): name: str; email: EmailStr; password: str
class AppInput(BaseModel): company: str; role: str; status: str = "Interested"; location: str = ""; salary: str = ""; link: str = ""; notes: str = ""
class AppOut(AppInput):
    id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)
class AnalyzeInput(BaseModel): resume_text: str; job_description: str = ""

@app.get("/health")
def health(): return {"status": "ok"}
@app.post("/api/v1/auth/register")
def register(body: Register, s: Session = Depends(db)):
    if len(body.password) < 8: raise HTTPException(422, "Password must be at least 8 characters")
    if s.scalar(select(User).where(User.email == body.email.lower())): raise HTTPException(409, "Email already registered")
    user = User(name=body.name.strip(), email=body.email.lower(), password_hash=pwd.hash(body.password)); s.add(user); s.commit(); s.refresh(user)
    return {"access_token": issue_token(user), "token_type": "bearer", "user": {"id": user.id, "name": user.name, "email": user.email}}
@app.post("/api/v1/auth/login")
def login(form: OAuth2PasswordRequestForm = Depends(), s: Session = Depends(db)):
    user = s.scalar(select(User).where(User.email == form.username.lower()))
    if not user or not pwd.verify(form.password, user.password_hash): raise HTTPException(401, "Incorrect email or password")
    return {"access_token": issue_token(user), "token_type": "bearer", "user": {"id": user.id, "name": user.name, "email": user.email}}
@app.get("/api/v1/users/me")
def me(user: User = Depends(current_user)): return {"id": user.id, "name": user.name, "email": user.email}
@app.get("/api/v1/applications", response_model=list[AppOut])
def list_apps(user: User = Depends(current_user), s: Session = Depends(db)):
    return list(s.scalars(select(Application).where(Application.user_id == user.id).order_by(Application.created_at.desc())))
@app.post("/api/v1/applications", response_model=AppOut, status_code=201)
def create_app(body: AppInput, user: User = Depends(current_user), s: Session = Depends(db)):
    if body.status not in {"Interested","Applied","Screening","Interviewing","Offer","Rejected","Withdrawn"}: raise HTTPException(422,"Invalid application status")
    item = Application(**body.model_dump(), user_id=user.id); s.add(item); s.commit(); s.refresh(item); return item
@app.patch("/api/v1/applications/{app_id}", response_model=AppOut)
def update_app(app_id: int, body: AppInput, user: User = Depends(current_user), s: Session = Depends(db)):
    item = owned_app(app_id,user,s)
    for key,value in body.model_dump().items(): setattr(item,key,value)
    s.commit(); s.refresh(item); return item
@app.delete("/api/v1/applications/{app_id}", status_code=204)
def delete_app(app_id: int, user: User = Depends(current_user), s: Session = Depends(db)):
    item=owned_app(app_id,user,s); s.delete(item); s.commit()
@app.get("/api/v1/analytics")
def analytics(user: User = Depends(current_user), s: Session = Depends(db)):
    apps=list(s.scalars(select(Application).where(Application.user_id==user.id)))
    month=datetime.now(timezone.utc).replace(day=1,tzinfo=None)
    return {"total":len(apps),"this_month":sum(bool(x.created_at and x.created_at.replace(tzinfo=None)>=month) for x in apps),"interviews":sum(x.status=="Interviewing" for x in apps),"offers":sum(x.status=="Offer" for x in apps),"by_status":{status:sum(x.status==status for x in apps) for status in ["Interested","Applied","Screening","Interviewing","Offer","Rejected","Withdrawn"]},"demo":False}

def keyword_match(resume, job):
    tokens=lambda text:set(re.findall(r"[a-z][a-z0-9+#.-]{1,}",text.lower()))
    stop={"with","that","this","from","your","have","will","role","years","work","team","able","using","into","and","the","for","are","our","you"}
    required=tokens(job)-stop; present=tokens(resume); matched=sorted(required&present); missing=sorted(required-present)
    score=round(100*len(matched)/max(1,len(required)))
    return {"score":score,"matched_skills":matched[:20],"missing_skills":missing[:20],"method":"Keyword overlap: matched distinct terms divided by distinct job-description terms after common-word filtering.","mode":"demo"}
@app.post("/api/v1/ai/job-match")
def match(body: AnalyzeInput, user: User = Depends(current_user)):
    if not body.resume_text.strip() or not body.job_description.strip(): raise HTTPException(422,"Resume text and job description are required")
    return keyword_match(body.resume_text,body.job_description)
@app.post("/api/v1/ai/resume-review")
def review(body: AnalyzeInput, user: User = Depends(current_user)):
    text=body.resume_text.strip()
    if not text: raise HTTPException(422,"Resume text is required")
    mode="demo"
    strengths=["Resume text is available for review"]
    improvements=[]
    if len(text)<800: improvements.append("Add measurable outcomes and context to each recent role.")
    if not re.search(r"\b\d+%?\b",text): improvements.append("Add numbers where they accurately describe your impact.")
    if not re.search(r"\b(experience|work history|employment)\b",text,re.I): improvements.append("Use a clearly labeled experience section.")
    result={"score":min(92,max(42,55+len(text)//250)),"strengths":strengths,"improvements":improvements or ["Tailor the summary and top skills to each target role."],"disclaimer":"ATS score is an estimate based on text structure and keyword coverage, not a score from a proprietary ATS."}
    key=os.getenv("OPENAI_API_KEY")
    if key:
        try:
            from openai import OpenAI
            response=OpenAI(api_key=key).chat.completions.create(model=os.getenv("OPENAI_MODEL","gpt-4o-mini"),response_format={"type":"json_object"},messages=[{"role":"system","content":"Review resume text. Return JSON with score (0-100), strengths (array), improvements (array), and disclaimer. Be specific and do not invent qualifications."},{"role":"user","content":text[:12000]}],timeout=25)
            import json
            result=json.loads(response.choices[0].message.content); result["disclaimer"]="ATS score is an estimate, not a proprietary ATS score."; mode="openai"
        except Exception as exc: result["ai_error"]="OpenAI unavailable; showing labeled demo review."
    result["mode"]=mode
    return result
@app.post("/api/v1/ai/interview")
def interview(body: AnalyzeInput, user: User = Depends(current_user)):
    role=body.job_description.strip() or "your target role"
    return {"mode":"demo","questions":[f"Tell me about a project that prepared you for {role}.","Describe a time you handled a difficult tradeoff.","How do you measure whether your work is successful?"],"note":"Starter questions are generated locally. Configure OPENAI_API_KEY for AI-generated practice."}
@app.post("/api/v1/resumes")
async def upload_resume(file: UploadFile = File(...), user: User = Depends(current_user), s: Session = Depends(db)):
    name=(file.filename or "resume").lower()
    if not name.endswith((".pdf",".docx")): raise HTTPException(415,"Upload a PDF or DOCX file")
    raw=await file.read(5*1024*1024+1)
    if len(raw)>5*1024*1024: raise HTTPException(413,"File exceeds 5 MB limit")
    try:
        if name.endswith(".pdf"):
            from pypdf import PdfReader
            import io
            text="\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(raw)).pages)
        else:
            from docx import Document
            import io
            text="\n".join(p.text for p in Document(io.BytesIO(raw)).paragraphs)
    except Exception: raise HTTPException(400,"Could not read resume file")
    if not text.strip(): raise HTTPException(422,"No readable text found in resume")
    item=Resume(user_id=user.id,filename=file.filename[:255],text=text[:50000]); s.add(item); s.commit(); s.refresh(item)
    return {"id":item.id,"filename":item.filename,"characters":len(text)}
