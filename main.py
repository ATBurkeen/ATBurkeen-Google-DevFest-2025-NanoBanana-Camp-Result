from fastapi import FastAPI, Request, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from openai import OpenAI
import os

app = FastAPI()

# Mount static files from the specific directory
# Using absolute path or relative path safely
static_path = "商务印书馆第五印刷所相关资料"
if os.path.exists(static_path):
    app.mount("/static", StaticFiles(directory=static_path), name="static")
else:
    print(f"Warning: Static directory '{static_path}' not found.")

templates = Jinja2Templates(directory="templates")

class ImageRequest(BaseModel):
    prompt: str
    api_key: str

@app.get("/")
async def read_root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    # 优先使用已有图片作为图标，若文件不存在则返回 204
    icon_path = os.path.join(static_path, "商务印书馆图片资料", "商务印书馆.png")
    if os.path.exists(icon_path):
        return FileResponse(icon_path)
    return JSONResponse(content={}, status_code=204)

@app.get("/.well-known/appspecific/com.chrome.devtools.json")
async def devtools_config():
    # 消除 Chrome DevTools 的 404 警告
    return JSONResponse(content={})

@app.post("/generate-image")
async def generate_image(req: ImageRequest):
    try:
        if not req.api_key:
            return {"error": "API key is required"}
        
        client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=req.api_key,
        )
        
        response = client.chat.completions.create(
            model="google/gemini-3-pro-image-preview",
            messages=[
                {
                    "role": "user",
                    "content": req.prompt
                }
            ],
            # The user's snippet used extra_body for modalities, which is correct for some multimodal endpoints
            extra_body={"modalities": ["image", "text"]}
        )
        
        message = response.choices[0].message
        
        # Check if images are in the response object (specific to this model's response structure via OpenRouter)
        # The user snippet implies: response.images (which might be attached to the message or the choice)
        # Standard OpenAI python lib returns an object where we access attributes.
        # However, 'images' is not a standard attribute of ChatCompletionMessage. 
        # OpenRouter/Gemini might return it in a specific way or it might be in the 'content' if it's a URL?
        # Re-reading user snippet: 
        # response = response.choices[0].message
        # if response.images: ...
        # This implies the python object has an 'images' attribute dynamically added or it's a dict access?
        # The standard OpenAI library models are Pydantic models. They don't accept arbitrary fields.
        # But the response from OpenRouter might be parsed into the `model_extra` or similar.
        # Let's look at how the snippet accessed it: response.images
        # If the client library is standard `openai`, `message` is a `ChatCompletionMessage`.
        # It likely won't have `.images`.
        # However, if the response payload contains `images`, the OpenAI library might put it in `tool_calls` or `content` or direct attribute if it's a custom return type?
        # Actually, for "google/gemini-3-pro-image-preview", it might return the image URL in the content text or a specific field.
        # BUT, the user snippet explicitly says: `if response.images:`.
        # The standard OpenAI python client strips unknown fields unless we access the raw dict.
        # We might need to access `response.model_dump()` or similar to find it if it's non-standard.
        # OR, the user is using a specific version or this is pseudo-code.
        # To be safe and robust, I will check `message.model_extra` or `message.dict()` (v0) / `message.model_dump()` (v1).
        # Let's try to inspect the raw response or handle it gracefully.
        
        # If I can't trust `.images` existing on the object, I should inspect `response.model_extra` if available (Pydantic v2) or `response` dict.
        # Wait, `response` is the ChatCompletion object. `response.choices[0].message` is the message.
        
        # Let's try to access it safely.
        # Using .model_dump() to get the full dict including extra fields
        
        msg_dict = message.model_dump(exclude_unset=False)
        image_url = None
        
        # Check for 'images' in the message dict (OpenRouter specific extension)
        if 'images' in msg_dict and msg_dict['images']:
             image_url = msg_dict['images'][0]['image_url']['url']
        # Fallback: check if it's in the content as a markdown image (common for some models)
        elif message.content and "http" in message.content:
            # Simple extraction if it's just a url in text
            import re
            urls = re.findall(r'https?://[^\s\)]+', message.content)
            if urls:
                image_url = urls[0]
        
        # If still not found, try the way user wrote it, assuming the library might handle it or it's a direct attribute
        if not image_url and hasattr(message, 'images'):
             images = getattr(message, 'images')
             if images:
                 image_url = images[0]['image_url']['url']

        if image_url:
            return {"url": image_url}
        else:
            # Fallback/Mock for testing if API fails to return structure
            # print(f"Debug: {msg_dict}")
            return {"error": "No image generated in response. Content: " + str(message.content)}

    except Exception as e:
        print(f"Error: {e}")
        return {"error": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
