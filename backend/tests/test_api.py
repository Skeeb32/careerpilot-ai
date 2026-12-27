import os
os.environ["DATABASE_URL"]="sqlite://"
os.environ["JWT_SECRET"]="test-secret-key"
from fastapi.testclient import TestClient
from app.main import app, Base, engine
import pytest
@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(engine); Base.metadata.create_all(engine)
    yield
client=TestClient(app)
def auth():
    r=client.post('/api/v1/auth/register',json={'name':'A User','email':'a@example.com','password':'correct-horse'}); assert r.status_code==200
    return {'Authorization':'Bearer '+r.json()['access_token']}
def test_registration_and_private_analytics():
    headers=auth()
    assert client.get('/api/v1/analytics',headers=headers).json()['total']==0
    assert client.get('/api/v1/analytics').status_code==401
def test_application_crud_and_isolation():
    h=auth(); other=client.post('/api/v1/auth/register',json={'name':'B User','email':'b@example.com','password':'correct-horse'}).json()
    r=client.post('/api/v1/applications',headers=h,json={'company':'Acme','role':'Engineer','status':'Applied'}); assert r.status_code==201
    app_id=r.json()['id']
    assert client.delete(f'/api/v1/applications/{app_id}',headers={'Authorization':'Bearer '+other['access_token']}).status_code==404
    assert len(client.get('/api/v1/applications',headers=h).json()['items'])==1
    assert client.delete(f'/api/v1/applications/{app_id}',headers=h).status_code==204
def test_job_match_and_resume_review_are_labeled_demo():
    h=auth()
    result=client.post('/api/v1/ai/job-match',headers=h,json={'resume_text':'Python SQL engineering','job_description':'Python SQL and Kubernetes'}).json()
    assert result['mode']=='demo' and 'python' in result['matched_skills']
    review=client.post('/api/v1/ai/resume-review',headers=h,json={'resume_text':'Software engineer'}).json()
    assert review['mode']=='demo' and 'proprietary ATS' in review['disclaimer']
def test_oauth_provider_status_is_explicit_without_credentials():
    result=client.get('/api/v1/auth/oauth/providers')
    assert result.status_code==200
    assert result.json()=={'google':False,'apple':False}
    assert client.get('/api/v1/auth/oauth/google').status_code==503
    assert client.get('/api/v1/auth/oauth/apple').status_code==503
def test_application_search_status_pagination_and_timing():
    headers=auth()
    for company,status in [('Acme','Applied'),('Acme Design','Interviewing'),('Northstar','Applied')]:
        assert client.post('/api/v1/applications',headers=headers,json={'company':company,'role':'Designer','status':status}).status_code==201
    response=client.get('/api/v1/applications?q=acme&status=Applied&limit=1&offset=0',headers=headers)
    page=response.json()
    assert page['total']==1 and page['limit']==1 and page['offset']==0 and len(page['items'])==1
    assert page['items'][0]['company']=='Acme'
    assert page['by_status']['Applied']==2 and page['by_status']['Interviewing']==1
    assert 'X-Process-Time' in response.headers and 'Server-Timing' in response.headers
