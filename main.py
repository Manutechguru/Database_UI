from fastapi import FastAPI, Depends, Request, Form, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from database import SessionLocal, engine
import models
import crud
import pandas as pd
import io

# Create tables
models.Base.metadata.create_all(bind=engine)

app = FastAPI()
templates = Jinja2Templates(directory="templates")

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Home redirect
@app.get("/", response_class=HTMLResponse)
def home():
    return RedirectResponse(url="/login")

# Login Page
@app.get("/login", response_class=HTMLResponse)
def get_login(request: Request):
    return templates.TemplateResponse("login.html", {
        "request": request,
        "msg": request.query_params.get("msg", ""),
        "error": request.query_params.get("error", "")
    })

# Login Logic
@app.post("/login", response_class=HTMLResponse)
def post_login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    user = crud.authenticate_user(db, email, password)
    if user:
        return RedirectResponse(url="/signup", status_code=303) if user.role == "admin" else RedirectResponse(url="/filter", status_code=303)
    return templates.TemplateResponse("login.html", {
        "request": request,
        "msg": "",
        "error": "The entered email or password is incorrect"
    })

# Signup Page
@app.get("/signup", response_class=HTMLResponse)
def get_signup(request: Request):
    return templates.TemplateResponse("signup.html", {
        "request": request,
        "msg": request.query_params.get("msg", ""),
        "error": request.query_params.get("error", "")
    })

# Signup Logic
@app.post("/signup", response_class=HTMLResponse)
def post_signup(
    request: Request,
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    phone_number: str = Form(...),
    db: Session = Depends(get_db)
):
    if crud.get_user_by_email(db, email):
        return templates.TemplateResponse("signup.html", {
            "request": request,
            "msg": "",
            "error": "Email already registered."
        })
    crud.create_user(db, username, email, password, phone_number, role="user")
    return RedirectResponse(url="/login?msg=Signup+successful!+Please+login.", status_code=303)

# Filter Page
@app.get("/filter", response_class=HTMLResponse)
def get_filter(request: Request):
    return templates.TemplateResponse("filter.html", {
        "request": request,
        "results": None,
        "skill": "",
        "location": "",
        "experience": "",
        "search_attempted": False
    })

# Filter Search Logic
@app.post("/filter", response_class=HTMLResponse)
def post_filter(
    request: Request,
    skill: str = Form(...),
    location: str = Form(None),
    experience: str = Form(None),
    db: Session = Depends(get_db)
):
    min_exp = max_exp = None
    if experience:
        experience = experience.strip()
        if "-" in experience:
            parts = experience.split("-")
            if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
                min_exp, max_exp = int(parts[0]), int(parts[1])
        elif experience.isdigit():
            min_exp = int(experience)

    skills_list = [s.strip().lower() for s in skill.split(",") if s.strip()]
    results = crud.search_candidates_with_all_skills(db, skills_list, location, min_exp, max_exp)

    return templates.TemplateResponse("filter.html", {
        "request": request,
        "results": results,
        "skill": skill,
        "location": location or "",
        "experience": experience or "",
        "search_attempted": True
    })

# Excel Download Logic
@app.post("/download_excel")
def download_excel(
    skill: str = Form(...),
    location: str = Form(""),
    experience: str = Form(""),
    db: Session = Depends(get_db)
):
    min_exp = max_exp = None
    if experience:
        experience = experience.strip()
        if "-" in experience:
            parts = experience.split("-")
            if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
                min_exp, max_exp = int(parts[0]), int(parts[1])
        elif experience.isdigit():
            min_exp = int(experience)

    skills_list = [s.strip().lower() for s in skill.split(",") if s.strip()]
    results = crud.search_candidates_with_all_skills(db, skills_list, location, min_exp, max_exp)

    data = [{
        "Name": r.candidate_name,
        "Contact": r.contact,
        "Email": r.email,
        "Location": r.location,
        "Skillset": r.skillset,
        "Experience": r.relevant_experience,
        "IT Exp": r.it_experience,
        "Education": r.education,
        "Company": r.company,
        "Resume": r.resumelinks,
        "Comment": r.comment,
        "Clients": r.clients,
        "Notice Period": r.notice_period,
    } for r in results]

    df = pd.DataFrame(data)
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine='xlsxwriter') as writer:
        df.to_excel(writer, index=False, sheet_name="Candidates")
    buffer.seek(0)

    return StreamingResponse(buffer,
        media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        headers={"Content-Disposition": "attachment; filename=candidates.xlsx"}
    )

# ✅ Upload CSV Page
@app.get("/upload_csv", response_class=HTMLResponse)
def get_upload_csv(request: Request):
    msg = request.query_params.get("msg", "")
    return templates.TemplateResponse("upload_csv.html", {"request": request, "msg": msg})

# ✅ Upload CSV Logic
@app.post("/upload_csv")
def upload_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    try:
        contents = file.file.read().decode("utf-8")
        df = pd.read_csv(io.StringIO(contents))
        df.columns = df.columns.str.strip().str.lower()

        required_columns = [
            'candidate_name', 'contact', 'email', 'location', 'skillset',
            'relevant_experience', 'it_experience', 'education', 'company',
            'resumelinks', 'comment', 'clients', 'notice_period'
        ]

        # ✅ Remove unwanted columns
        df = df.drop(columns=[col for col in df.columns if col.strip().lower() in ['id', 'unnamed: 0']], errors='ignore')

        # ✅ Validate columns
        for col in required_columns:
            if col not in df.columns:
                return HTMLResponse(f"Missing required column: {col}", status_code=400)

        # ✅ Replace NaN with None
        df = df.where(pd.notnull(df), None)

        # ✅ Insert into database
        candidates = [
            models.Candidate(
                candidate_name=row['candidate_name'],
                contact=row['contact'],
                email=row['email'],
                location=row['location'],
                skillset=row['skillset'],
                relevant_experience=row['relevant_experience'],
                it_experience=row['it_experience'],
                education=row['education'],
                company=row['company'],
                resumelinks=row['resumelinks'],
                comment=row['comment'],
                clients=row['clients'],
                notice_period=row['notice_period']
            ) for _, row in df.iterrows()
        ]

        db.add_all(candidates)
        db.commit()

        # ✅ Redirect with success message
        return RedirectResponse(url="/upload_csv?msg=Your+file+was+successfully+uploaded!", status_code=303)

    except Exception as e:
        return HTMLResponse(f"Error uploading CSV: {str(e)}", status_code=500)

# Logout
@app.get("/logout", response_class=HTMLResponse)
def logout():
    return RedirectResponse(url="/login")
