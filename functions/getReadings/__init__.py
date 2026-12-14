import json
import azure.functions as func

def main(req: func.HttpRequest, docs: func.DocumentList) -> func.HttpResponse:
    keys = ("deviceId", "temperature", "humidity", "vpd", "status", "timestamp")
    rows = [{k: d.get(k) for k in keys} for d in docs]
    return func.HttpResponse(json.dumps(rows), mimetype="application/json")
