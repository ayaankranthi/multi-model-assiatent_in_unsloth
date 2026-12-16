## intro
A UI-based chat assistant that discovers text models from an OpenAI-compatible API and lets you choose one before starting a conversation.

The assistant keeps the conversation history in memory and sends it with each new request. It supports providers such as Unsloth Studio, Ollama, OpenAI-compatible services, and other APIs that implement the OpenAI chat completions and models endpoints.

- Lists available models from the configured API
- Filters out common non-text models, including vision, audio, image, video, embedding, and text-to-speech models
- Saves a system prompt locally for every conversation
- Keeps chat context for the duration of the terminal session
- Runs entirely in the terminal

## API support

Create a `.env` file in the project root:

```env
BASE_URL="base-url-to-your-api/v1"
API_AUTH_TOKEN="your-api-key"
```

`BASE_URL` must point to the provider's OpenAI-compatible `/v1` API. Set `API_AUTH_TOKEN` to the provider's API key. You can use `ollama` or another placeholder value for providers that do not require authentication.

On the first run, the assistant asks for a system prompt and saves it in `.sysp.txt`. If this file already exists, it prints its path and continues using the saved prompt.

You can edit `.sysp.txt` directly at any time to change the assistant's system prompt.

## User maual
### Download python
if your on mac or windows go to https://www.python.org/downloads/ and download python 3.16, 3.16.x or the latest version or if your on  a linux based OS:
* **Ubuntu / Debian:**
  ```bash
  sudo apt update && sudo apt install python3 python3-pip python3-venv
  ```
* **Fedora / RHEL:**
  ```bash
  sudo dnf install python3 python3-pip
  ```
* **Arch Linux:**
  ```bash
  sudo pacman -S python python-pip
  ```
* **Using `uv` (recommended for simple a venv):**
  ```bash
  curl -LsSf https://astral.sh | sh
  uv python install 3.16
  ```
### Requirements

- Python 3.16 or later
- An OpenAI-compatible API endpoint
- An API key, if your provider requires authentication

### Installation

Clone the repository and install the dependencies:

```bash
git clone https://github.com/ayaankranthi/multi-model-assiatent.git
cd multi-model-assiatent
python -m pip install -r requirements.txt
# python3 on mac with M4 chip or a newer version of mac not on M3, older or intel based MACs
```

### Running the assistant

From the project root, run:

```bash
python UI.py
```
for windows and
```bash
python3 UI.py
```
for macOS and linux
The assistant will:

1. Load the system prompt from `.sysp.txt`.
2. Retrieve the available models from `BASE_URL`.
3. Display the text models and ask you to select one by number.
4. Start an interactive chat session.

Enter a message after the `>>> ` prompt. End the session with `/bye`, `/exit`, or `/quit`.


## note
this is a work in progress, I am yet to make the UI or GUI there is no CLI and I will be done by JAN 1 2027.
I will make a .dmg, a .exe and a .bin for the GUI
