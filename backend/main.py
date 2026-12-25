from fastapi import FastAPI
from pydantic import BaseModel, Field

from rejection import explain
from validator import autofix, validate

app = FastAPI(title="Validador de XML Fiscal", version="3.0.0",
              description="Conferências locais de NF-e/NFC-e e orientação de correção no ERP.")


class XmlPayload(BaseModel):
    xml_content: str = Field(min_length=1, max_length=2_000_000)
    uf: str = Field(default="", max_length=2)


class RejectionPayload(BaseModel):
    rejeicao: str = Field(min_length=1, max_length=200_000)
    xml_content: str = Field(default="", max_length=2_000_000)


@app.get("/api/health")
def health():
    return {"status": "ok", "version": app.version}


@app.post("/api/validar")
def validar(payload: XmlPayload):
    return validate(payload.xml_content, payload.uf)


@app.post("/api/autofix")
def corrigir(payload: XmlPayload):
    return autofix(payload.xml_content)


@app.post("/api/rejeicao")
def rejeicao(payload: RejectionPayload):
    return explain(payload.rejeicao, payload.xml_content)
