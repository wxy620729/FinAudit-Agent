from modules.report.api_router import router as case_report_router
from modules.case.api_router import router as case_audit_router
from modules.report.pdf_router import router as pdf_report_router
from modules.agent.customer_agent_v22 import CustomerAuditAgentV22
from modules.agent.customer_agent_v2 import CustomerAuditAgentV2
from modules.agent.customer_agent import CustomerAuditAgent
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from modules.customer.rules import audit_customer_info
from modules.video.mock_audit import mock_video_audit
from modules.video.api_router import router as video_audit_router
from modules.agent.mock_agent import generate_mock_report

app = FastAPI(
    title="证券业务智能审核系统",
    description="证券业务智能审核研究原型",
    version="0.1.0"
)
app.include_router(video_audit_router)
app.include_router(case_audit_router)
app.include_router(case_report_router)
app.include_router(pdf_report_router)
app.mount(
    "/ui",
    StaticFiles(directory="frontend", html=True),
    name="ui"
)

app.mount(
    "/files",
    StaticFiles(directory="outputs"),
    name="files"
)
@app.get("/health")
def health():
    return {"status": "ok", "message": "FinAudit Agent is running"}

class CustomerInfo(BaseModel):
    occupation: str
    company: str
    address: str

class VideoRequest(BaseModel):
    file_name: str

@app.post("/audit/customer")
def audit_customer(data: CustomerInfo):
    return audit_customer_info(data.occupation, data.company, data.address)

@app.post("/audit/video/mock")
def audit_video_mock(data: VideoRequest):
    return mock_video_audit(data.file_name)

@app.post("/report/mock")
def report_mock(data: CustomerInfo):
    customer_result = audit_customer_info(data.occupation, data.company, data.address)
    return generate_mock_report(customer_result)
agent = CustomerAuditAgent()


@app.post("/audit/customer/agent")
def audit_customer_agent(data: CustomerInfo):
    customer = {
        "occupation": data.occupation,
        "company": data.company,
        "address": data.address,
    }

    return agent.run(customer)
agent_v2 = CustomerAuditAgentV2()


@app.post("/audit/customer/agent/v2")
def audit_customer_agent_v2(data: CustomerInfo):
    customer = {
        "occupation": data.occupation,
        "company": data.company,
        "address": data.address,
    }

    return agent_v2.run(customer)
agent_v22 = CustomerAuditAgentV22()


@app.post("/audit/customer/agent/v2.2")
def audit_customer_agent_v22(data: CustomerInfo):
    customer = {
        "occupation": data.occupation,
        "company": data.company,
        "address": data.address,
    }

    return agent_v22.run(customer)