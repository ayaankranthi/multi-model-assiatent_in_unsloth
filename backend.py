from dotenv import load_dotenv
import os
import re
import base64
from openai import OpenAI
import prompt_toolkit as ptk
import os
import getpass

try:
    with open(os.getcwd()+".env", mode="r") as file:
        file.read()
except FileNotFoundError:
    url = getpass.getpass("enter API base URL: ")
    key = getpass.getpass("enter your API key: ")
    with open(os.getcwd()+".env", mode="w") as file:
        file.write(f"""
API_AUTH_TOKEN={key}
BASE_URL={url}
""")

def setup():
    global sysp
    global model
    global client
    global saved_prompt
    global AI_MESSAGE_END_AND_START
    global available_models
    global image_models
    global text_models
    sysp = ptk.prompt(message="enter system prompt: ", default="""you are a coding agent, call the user \'[your name/what you want to be called by the AI]\' and you have accses to other models:
, use this format for model calls:
***{model}, {prompt}*** for video, \'**\' for image and \'*\' for audio""") # init system prompt

    try:
        with open(os.getcwd()+"/.sysp.txt", mode="x") as path:
                path.write(sysp)
    except FileExistsError:
            print(f"\nsystem prompt alredy set go to {os.getcwd()}/.sysp.txt\n")
    load_dotenv()

    with open(os.getcwd()+"/.sysp.txt", mode="r") as file:
        saved_prompt = file.read()
    client = OpenAI(
        base_url=os.getenv("BASE_URL"),
        api_key=os.getenv("API_AUTH_TOKEN"),
    )

    non_text_keywords = (
        # Vision & Omni
        "vl", "vision", "omni",
        # Audio & Speech
        "whisper", "tts", "orpheus",
        # Embeddings
        "embedding", "embed",
        # Image & Video Generation
        "image", "video", "flux", "ltx", "minimax-h3", "wan", "hunyuan", "mochi", "cogvideo",
        # decision
        "jev", "julia", "decide"
    )

    AI_MESSAGE_END_AND_START = "\n"
    available_models = [m.id for m in client.models.list().data]
    image_models = [
        model_id for model_id in available_models
        if any(keyword in model_id.lower() for keyword in (
            "image", "flux", "sd", "stable-diffusion", "diffusion"
        ))
    ]
    text_models = [
        model_id for model_id in available_models
        if not any(kw in model_id.lower() for kw in non_text_keywords)
    ]

    model_list = "\n\nAvailable model IDs:\n" + "\n".join(
        f"- {model_id}" for model_id in available_models
    )
    routing_rules = (
        "\n\nModel routing rules:\n"
        "- When the user requests an image, do not claim that image generation is unavailable. "
        "Call an image model using exactly **model-id, prompt**.\n"
        "- For video use exactly ***model-id, prompt***.\n"
        "- For audio use exactly *model-id, prompt*.\n"
        "- Use only model IDs from the list above and do not add explanatory text around a call."
    )
    if image_models:
        routing_rules += "\nImage-capable models: " + ", ".join(image_models)
    saved_prompt = saved_prompt.rstrip() + model_list + routing_rules

    for i in range(len(text_models)):
        print(f"{i + 1}: {text_models[i]}")
    model = int(input(f"enter 1-{i + 1} model ID: "))
    model = text_models[model - 1]

def genarate_response():
    return client.chat.completions.create(
            model=model,
            messages=messages)


def call_specialized_model(target_model, prompt, media_type):
    """Call a specialized model and return text or renderable image data."""
    # Some providers expose image models under a video-like name. If the
    # requested prompt explicitly asks for an image, use the image endpoint.
    if media_type == "video" and re.search(
        r"\b(image|photo|photograph|picture|illustration|render)\b",
        prompt,
        re.IGNORECASE,
    ):
        media_type = "image"

    if media_type == "image":
        response = client.images.generate(
            model=target_model.strip(),
            prompt=prompt.strip(),
        )
        image = response.data[0]
        image_url = getattr(image, "url", None)
        if image_url:
            return f"__IMAGE_URL__:{image_url}"

        image_base64 = getattr(image, "b64_json", None)
        if image_base64:
            # Flet can display a data URL directly.
            return f"__IMAGE_DATA__:{base64.b64encode(base64.b64decode(image_base64)).decode()}"

        return "Image model returned no image data."

    # Audio and video providers vary more widely, so retain the compatible
    # chat-completions route for those model types.
    response = client.chat.completions.create(
        model=target_model.strip(),
        messages=[{"role": "user", "content": prompt.strip()}],
    )
    return response.choices[-1].message.content or ""


def resolve_specialized_calls(text):
    """Execute model-call markers returned by the text model.

    Supported formats are documented in the system prompt:
    ***model, prompt*** for video, **model, prompt** for image, and
    *model, prompt* for audio.
    """
    call_pattern = re.compile(
        r"(?P<video>\*\*\*(?P<video_model>[^,\n]+),\s*(?P<video_prompt>.*?)\*\*\*)"
        r"|(?P<image>\*\*(?P<image_model>[^,\n]+),\s*(?P<image_prompt>.*?)\*\*)"
        r"|(?P<audio>\*(?P<audio_model>[^,\n]+),\s*(?P<audio_prompt>.*?)\*)",
        re.DOTALL,
    )

    def replace_call(match):
        media_type = "video" if match.group("video") else "image" if match.group("image") else "audio"
        target_model = match.group(f"{media_type}_model").strip()
        prompt = match.group(f"{media_type}_prompt").strip()
        try:
            result = call_specialized_model(target_model, prompt, media_type)
            return f"\n[{media_type} model: {target_model}]\n{result}\n"
        except Exception as error:
            return f"\n[{media_type} model error: {error}]\n"

    # One pass prevents markers inside a generated response from triggering
    # additional, unintended model calls.
    return call_pattern.sub(replace_call, text)


setup()
messages = [{"role": "system", "content": saved_prompt}]
def genarate_resopnse_with_exit(user_input):
    if not user_input in ["/bye", "/exit", "/quit"]:
            messages.append({"role": "user", "content": user_input})
            response = genarate_response()
            response_text = response.choices[-1].message.content or ""
            response_text = resolve_specialized_calls(response_text)

            # Fallback for models that refuse to emit the image-call marker.
            image_request = re.search(
                r"\b(generate|create|make|draw|render)\b.*\b(image|photo|picture|illustration)\b",
                user_input,
                re.IGNORECASE | re.DOTALL,
            )
            if image_request and image_models and "__IMAGE_" not in response_text:
                image_model = image_models[0]
                image_result = call_specialized_model(image_model, user_input, "image")
                response_text = f"[image model: {image_model}]\n{image_result}"

            messages.append({"role": "assistant", "content": response_text})
            response = AI_MESSAGE_END_AND_START+response_text+AI_MESSAGE_END_AND_START
    else:
        response = str(AI_MESSAGE_END_AND_START+f"bye, thanks for chating with {model} and happy coding.")
    return response
def get_models():
    """Return only models suitable for the main text chat dropdown."""
    return list(text_models)


def get_all_models():
    """Return every discovered model for specialized model routing."""
    return list(available_models)


def configure_api(base_url, api_key):
    """Replace the active API client and refresh the model catalog."""
    global client
    global available_models
    global image_models
    global text_models

    client = OpenAI(base_url=base_url.strip(), api_key=api_key.strip())
    available_models = [m.id for m in client.models.list().data]
    image_models = [
        model_id for model_id in available_models
        if any(keyword in model_id.lower() for keyword in (
            "image", "flux", "sd", "stable-diffusion", "diffusion"
        ))
    ]
    text_models = [
        model_id for model_id in available_models
        if not any(kw in model_id.lower() for kw in (
            "vl", "vision", "omni", "whisper", "tts", "orpheus",
            "embedding", "embed", "image", "video", "flux", "ltx",
            "minimax-h3", "wan", "hunyuan", "mochi", "cogvideo",
            "jev", "julia", "decide"
        ))
    ]
