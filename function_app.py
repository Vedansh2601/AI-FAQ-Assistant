import azure.functions as func
import json
import logging
from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient

app = func.FunctionApp()

PROJECT_ENDPOINT = "https://hiremind-ai-dev-resource.services.ai.azure.com/api/projects/hiremind-ai-dev"
AGENT_NAME = "FAQ-Assistant"


@app.route(route="Faq", auth_level=func.AuthLevel.ANONYMOUS)
def Faq(req: func.HttpRequest) -> func.HttpResponse:
    logging.info('FAQ function triggered.')

    try:
        req_body = req.get_json()
    except ValueError:
        return func.HttpResponse(
            json.dumps({"error": "Request body must be valid JSON."}),
            status_code=400,
            mimetype="application/json"
        )

    question = req_body.get("question")
    if not question or not question.strip():
        return func.HttpResponse(
            json.dumps({"error": "Please provide a 'question' field."}),
            status_code=400,
            mimetype="application/json"
        )

    # Optional: continue a previous conversation
    previous_response_id = req_body.get("previous_response_id")

    try:
        credential = DefaultAzureCredential()
        project_client = AIProjectClient(
            endpoint=PROJECT_ENDPOINT,
            credential=credential,
            allow_preview=True,
        )

        openai_client = project_client.get_openai_client(agent_name=AGENT_NAME)

        create_kwargs = {"input": question}
        if previous_response_id:
            create_kwargs["previous_response_id"] = previous_response_id

        response = openai_client.responses.create(**create_kwargs)

        answer = response.output_text
        response_id = response.id

        # Extract source document names from file search citations
        sources = []
        for item in response.output:
            if getattr(item, "type", None) == "message":
                for content_item in getattr(item, "content", []):
                    for annotation in getattr(content_item, "annotations", []) or []:
                        if getattr(annotation, "type", None) == "file_citation":
                            filename = getattr(annotation, "filename", None)
                            if filename and filename not in sources:
                                sources.append(filename)

        logging.info(f"Answer sourced from: {sources}")

    except Exception as e:
        logging.error(f"Error calling agent: {str(e)}")
        return func.HttpResponse(
            json.dumps({"error": "Something went wrong while generating the answer."}),
            status_code=500,
            mimetype="application/json"
        )

    return func.HttpResponse(
        json.dumps({
            "answer": answer,
            "response_id": response_id,
            "sources": sources
        }),
        status_code=200,
        mimetype="application/json"
    )