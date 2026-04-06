import os
import sys
import asyncio
from dotenv import load_dotenv
from fastapi import FastAPI, Request, Form
from fastapi.responses import Response
import uvicorn

load_dotenv()
sys.path.append(
    os.path.dirname(os.path.dirname(__file__))
)

from groq import RateLimitError
from rag.chain import build_rag_chain, ask_question
from rag.memory import memory_store
from utils.formatter import format_whatsapp_response
from utils.image_handler import process_whatsapp_image
from utils.voice_handler import process_whatsapp_audio

app = FastAPI(
    title="Commando Networks RAG Bot",
    description="WhatsApp chatbot for COMMANDO Networks",
    version="3.0.0"
)

ABUSIVE_WORDS = [
    "stupid", "idiot", "dumb", "moron", "fool",
    "useless", "terrible", "awful", "worthless",
    "pathetic", "jerk", "rubbish", "trash",
    "nonsense", "loser", "crap", "ridiculous",
    "hopeless", "garbage", "waste"
]

ABUSIVE_PHRASES = [
    "you are so", "so stupid", "very stupid",
    "what a joke", "this is trash", "you suck",
    "piece of junk", "so useless", "very useless",
    "totally useless", "what rubbish",
    "you idiot", "you fool", "such a waste",
    "shut up", "you are dumb", "you are stupid",
    "you are useless", "you are awful",
    "you are pathetic", "you are worthless"
]

ABUSIVE_REPLY = (
    "I am here to help with COMMANDO Networks "
    "products.\n\n"
    "Please keep our conversation respectful "
    "and I will do my best to assist you.\n\n"
    "What would you like to know?"
)


def is_abusive(text: str) -> bool:
    text_lower = text.lower().strip()
    words = text_lower.split()
    for word in words:
        clean = word.strip(".,!?;:'\"")
        if clean in ABUSIVE_WORDS:
            return True
    for phrase in ABUSIVE_PHRASES:
        if phrase in text_lower:
            return True
    return False


print("Starting RAG pipeline...")
retriever, llm, new_query_prompt, continuation_prompt = (
    build_rag_chain()
)
print("RAG pipeline ready\n")


def twiml_reply(message: str) -> Response:
    message = message.replace("&", "and")
    message = message.replace("<", "")
    message = message.replace(">", "")
    message = message.replace('"', "'")

    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Response>'
        f'<Message>{message}</Message>'
        '</Response>'
    )

    print(f"TwiML: {xml[:80]}")

    return Response(
        content=xml,
        media_type="text/xml"
    )


async def get_rag_response(
    question: str,
    history: str,
    last_topic: str,
    intent: str,
    pending_followup: str,
    last_followup: str
) -> dict:
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(
        None,
        lambda: ask_question(
            retriever=retriever,
            llm=llm,
            new_query_prompt=new_query_prompt,
            continuation_prompt=continuation_prompt,
            question=question,
            chat_history=history,
            last_topic=last_topic,
            intent=intent,
            pending_followup=pending_followup,
            last_followup=last_followup
        )
    )
    return result


@app.get("/")
async def root():
    return {
        "status": "running",
        "bot": "Commando Networks RAG Bot",
        "version": "3.0.0",
        "features": ["text", "image-ocr", "voice"],
        "vectors": "471 loaded",
        "model": "llama-3.3-70b-versatile"
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "active_users": len(
            memory_store.get_active_users()
        ),
        "rag_pipeline": "ready"
    }


@app.get("/favicon.ico")
async def favicon():
    return Response(
        content=b"",
        media_type="image/x-icon"
    )


@app.post("/webhook")
async def whatsapp_webhook(
    request: Request,
    Body: str = Form(default=""),
    From: str = Form(default=""),
    MediaUrl0: str = Form(default=""),
    MediaContentType0: str = Form(default=""),
    NumMedia: str = Form(default="0")
):
    user_message = Body.strip()
    user_id = From.strip()
    num_media = (
        int(NumMedia) if NumMedia.isdigit() else 0
    )

    print(
        f"\nMessage from {user_id}: '{user_message}'"
    )

    # ── Voice note ─────────────────────────────
    if num_media > 0 and any(
        t in MediaContentType0
        for t in [
            "audio/ogg", "audio/mpeg",
            "audio/mp4", "audio/wav"
        ]
    ):
        print("Voice note received")

        # Separate timeout for voice processing
        # Whisper can take up to 20 seconds
        try:
            loop = asyncio.get_event_loop()
            transcribed = await asyncio.wait_for(
                loop.run_in_executor(
                    None,
                    lambda: process_whatsapp_audio(
                        MediaUrl0, MediaContentType0
                    )
                ),
                timeout=25.0
            )
        except asyncio.TimeoutError:
            print("Voice transcription timed out")
            return twiml_reply(
                "Your voice note took too long "
                "to process.\n\n"
                "Please try a shorter message "
                "or type your question directly."
            )

        if transcribed:
            user_message = transcribed
            print(f"Transcript: {user_message}")
        else:
            return twiml_reply(
                "I received your voice note but "
                "could not transcribe it.\n\n"
                "Please speak clearly and try again "
                "or type your question."
            )

    # ── Image ──────────────────────────────────
    elif num_media > 0 and (
        MediaContentType0.startswith("image/")
    ):
        print("Image received")
        extracted = process_whatsapp_image(
            MediaUrl0, MediaContentType0
        )
        if extracted:
            user_message = extracted
            print(f"OCR: {user_message}")
        else:
            return twiml_reply(
                "I received your image but could "
                "not read text from it.\n\n"
                "Please send a clearer image or "
                "type your question."
            )

    if not user_message:
        return twiml_reply(
            "Sorry I did not receive any message. "
            "Please try again."
        )

    if is_abusive(user_message):
        print(f"Abusive: {user_message}")
        return twiml_reply(ABUSIVE_REPLY)

    if user_message.lower() in [
        "reset", "clear", "start over"
    ]:
        memory_store.clear_history(user_id)
        return twiml_reply(
            "Conversation cleared!\n\n"
            "How can I help you with "
            "COMMANDO Networks products?"
        )

    if user_message.lower() in [
        "hi", "hello", "hey", "start", "joined"
    ]:
        return twiml_reply(
            "Hello! I am the COMMANDO Networks "
            "assistant.\n\n"
            "I can help you with:\n"
            "- Product specifications\n"
            "- Switch features and models\n"
            "- PoE capabilities\n"
            "- Stacking information\n\n"
            "You can also send an image or voice "
            "note with your question!\n\n"
            "What would you like to know?"
        )

    try:
        history = memory_store.get_history_string(
            user_id
        )
        last_topic = memory_store.get_last_topic(
            user_id
        )
        pending_followup = (
            memory_store.get_pending_followup(
                user_id
            )
        )

        # Resolve intent and enrich message
        enriched_message, intent = (
            memory_store.resolve_message(
                user_id, user_message
            )
        )

        print(f"Intent: {intent}")
        print(f"Enriched: {enriched_message}")
        print(f"Last topic: {last_topic}")
        print(f"Pending followup: {pending_followup}")

        try:
            result = await asyncio.wait_for(
                get_rag_response(
                    enriched_message,
                    history,
                    last_topic,
                    intent,
                    pending_followup,
                    pending_followup
                ),
                timeout=13.0
            )
        except asyncio.TimeoutError:
            print("Timeout")
            return twiml_reply(
                "I am processing your request.\n\n"
                "Please send your question again."
            )

        answer = result["answer"]
        sources = result["sources"]
        followup = result.get("followup", "")

        # Store new follow-up
        memory_store.set_pending_followup(
            user_id, followup
        )

        memory_store.add_message(
            user_id, user_message, answer
        )

        formatted = format_whatsapp_response(
            answer, sources, followup
        )

        print(
            f"Sent — Intent: {intent} "
            f"Sources: {sources}"
        )

        return twiml_reply(formatted)

    except RateLimitError:
        print("Rate limit")
        return twiml_reply(
            "I am temporarily at capacity.\n\n"
            "Please try again in 10-15 minutes."
        )

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return twiml_reply(
            "Sorry I encountered an error. "
            "Please send your question again."
        )


@app.post("/ask")
async def ask_direct(request: Request):
    body = await request.json()
    question = body.get("question", "")
    user_id = body.get("user_id", "api_test")

    if not question:
        return {"error": "No question provided"}

    if is_abusive(question):
        return {
            "question": question,
            "answer": ABUSIVE_REPLY,
            "sources": [],
            "chunks_used": 0,
            "followup": "",
            "intent": "abusive"
        }

    history = memory_store.get_history_string(
        user_id
    )
    last_topic = memory_store.get_last_topic(
        user_id
    )
    pending_followup = (
        memory_store.get_pending_followup(user_id)
    )

    enriched, intent = memory_store.resolve_message(
        user_id, question
    )

    print(
        f"Intent: {intent} | "
        f"Topic: {last_topic} | "
        f"Enriched: {enriched}"
    )

    try:
        result = await asyncio.wait_for(
            get_rag_response(
                enriched,
                history,
                last_topic,
                intent,
                pending_followup,
                pending_followup
            ),
            timeout=25.0
        )

        followup = result.get("followup", "")
        memory_store.set_pending_followup(
            user_id, followup
        )
        memory_store.add_message(
            user_id, question, result["answer"]
        )

        return {
            "question": question,
            "answer": result["answer"],
            "sources": result["sources"],
            "chunks_used": result["docs_retrieved"],
            "followup": followup,
            "intent": intent
        }

    except asyncio.TimeoutError:
        return {
            "question": question,
            "answer": (
                "Request timed out. Please try again."
            ),
            "sources": [],
            "chunks_used": 0,
            "followup": "",
            "intent": intent
        }

    except RateLimitError:
        return {
            "question": question,
            "answer": (
                "Rate limit. Try in 15 minutes."
            ),
            "sources": [],
            "chunks_used": 0,
            "followup": "",
            "intent": intent
        }

    except Exception as e:
        return {
            "question": question,
            "answer": f"Error: {str(e)}",
            "sources": [],
            "chunks_used": 0,
            "followup": "",
            "intent": intent
        }


if __name__ == "__main__":
    uvicorn.run(
        "api.main:app",
        host="0.0.0.0",
        port=8001,
        reload=False
    )