# The Pitch Visualizer

The Pitch Visualizer is a Streamlit app that turns a written narrative into a visual storyboard. Paste a product pitch, customer story, campaign idea, or short scene, choose a visual style, and the app generates 3 to 5 storyboard panels with AI-written scene prompts and rendered images.

The app uses Groq for fast narrative analysis and prompt generation. For image rendering, it uses Cloudflare Workers AI when Cloudflare credentials are configured, and falls back to Pollinations.ai when Cloudflare credentials are not available.

## Capabilities

- Splits a narrative into 3 to 5 meaningful story beats.
- Converts each story beat into a detailed image-generation prompt.
- Supports cinematic, digital art, corporate, oil painting, sci-fi, and film noir styles.
- Preserves visual consistency by reusing style instructions and character descriptions across scenes.
- Generates images through Cloudflare Workers AI with API-key authentication.
- Falls back to Pollinations.ai models such as `flux`, `flux-realism`, and `turbo`.
- Displays each scene with its generated image, source text, and expandable AI prompt.
- Fetches image bytes server-side so request failures are visible in the app.

## Tech Stack

| Layer | Technology |
| --- | --- |
| App framework | Streamlit |
| Language | Python 3.10+ |
| LLM provider | Groq |
| LLM model | `llama-3.3-70b-versatile` |
| Primary image provider | Cloudflare Workers AI |
| Default Cloudflare image model | `@cf/stabilityai/stable-diffusion-xl-base-1.0` |
| Fallback image provider | Pollinations.ai |

## Project Structure

```text
DarvixAI/
|-- app.py
|-- README.md
|-- requirements.txt
|-- .gitignore
`-- .streamlit/
    |-- secrets.toml
    `-- secrets.toml.example
```

`secrets.toml` contains local credentials and should never be committed. The `.gitignore` file excludes it.

## Setup

### 1. Open the project

```bash
cd DarvixAI
```

If you are starting from a remote repository:

```bash
git clone <your-repo-url>
cd DarvixAI
```

### 2. Create a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS or Linux:

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API keys

Create your local Streamlit secrets file:

```bash
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
```

On Windows PowerShell:

```powershell
Copy-Item .streamlit\secrets.toml.example .streamlit\secrets.toml
```

Then edit `.streamlit/secrets.toml`.

Minimum required configuration:

```toml
GROQ_API_KEY = "gsk_your_groq_api_key_here"
```

Recommended configuration with Cloudflare image generation:

```toml
GROQ_API_KEY = "gsk_your_groq_api_key_here"
CLOUDFLARE_ACCOUNT_ID = "your_32_character_cloudflare_account_id"
CLOUDFLARE_API_TOKEN = "your_cloudflare_workers_ai_token"
CLOUDFLARE_IMAGE_MODEL = "@cf/stabilityai/stable-diffusion-xl-base-1.0"
```

### 5. Get a Groq API key

1. Open the Groq console.
2. Create or copy an API key.
3. Paste it into `.streamlit/secrets.toml` as `GROQ_API_KEY`.

The Groq key is required because the app uses Groq to segment the narrative and create visual prompts.

### 6. Get a Cloudflare Workers AI token

Cloudflare is optional but recommended for API-key-based image generation.

1. Open the Cloudflare dashboard.
2. Select the account you want to use.
3. Copy the account ID into `CLOUDFLARE_ACCOUNT_ID`.
4. Create a Workers AI API token.
5. Make sure the token is scoped to the same account.
6. Give it Workers AI read and edit access.
7. Paste only the token value into `CLOUDFLARE_API_TOKEN`.

Do not include `Bearer ` in the secret value. Use this:

```toml
CLOUDFLARE_API_TOKEN = "abc123..."
```

Not this:

```toml
CLOUDFLARE_API_TOKEN = "Bearer abc123..."
```

If Cloudflare returns `HTTP 401` with `Authentication error`, the token is invalid, expired, copied incorrectly, or not scoped to the account in `CLOUDFLARE_ACCOUNT_ID`.

### 7. Run the app

```bash
streamlit run app.py
```

Open the local URL Streamlit prints, usually:

```text
http://localhost:8501
```

If port `8501` is already in use:

```bash
streamlit run app.py --server.port 8502
```

## Usage

1. Paste a narrative into the text area.
2. Choose a visual style.
3. Click `Generate Storyboard`.
4. Wait for Groq to create the scene plan and image prompts.
5. Wait for Cloudflare or Pollinations to render each image.
6. Expand `View AI Prompt` under any panel to inspect the prompt used for that image.

Example narrative:

```text
Sarah's bakery was drowning in manual order tracking. She discovered our platform on a Tuesday morning. Within one hour, her workflow was automated. By Friday, she had taken on three new wholesale clients. Today, her bakery has doubled in revenue.
```

## Image Provider Behavior

The app decides which image provider to use at runtime:

- If `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_TOKEN` are present, it uses Cloudflare Workers AI.
- If either Cloudflare value is missing, it uses Pollinations.ai as a fallback.

Cloudflare images are requested through:

```text
https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{model}
```

Pollinations fallback images are requested from:

```text
https://image.pollinations.ai/prompt/{prompt}
```

The app fetches images on the Python side, validates the response content type, and then passes image bytes to Streamlit. This makes provider failures easier to debug than sending a remote image URL directly to the browser.

## Design Choices

### Groq for narrative analysis

The app uses Groq because storyboard generation benefits from low-latency text generation. The model is not asked to render images. It acts as a creative director: it reads the story, identifies meaningful beats, and writes image-generation prompts.

### Scene segmentation

The prompt instructs the model to create 3 to 5 scenes rather than splitting on every sentence. This helps preserve narrative flow:

- Opening context
- Tension or problem
- Discovery or turning point
- Transformation or outcome
- Closing proof point

This produces fewer, stronger panels instead of many weak illustrations.

### Prompt Engineering Methodology

The system prompt asks the LLM to return strict JSON with this shape:

```json
[
  {
    "scene_number": 1,
    "scene_text": "source or paraphrased story excerpt",
    "visual_prompt": "detailed image prompt"
  }
]
```

The prompt-engineering strategy focuses on:

- Specificity: Each image prompt includes setting, time of day, lighting, mood, characters, colors, and camera composition.
- Cinematic direction: Prompts include camera language such as establishing shot, low-angle hero shot, shallow depth of field, rim light, or wide-angle composition.
- Depth cues: The LLM is told to include foreground and background elements so generated images feel less flat.
- Texture and atmosphere: Prompts ask for material details like glass, leather, fog, steam, office lighting, or street reflections.
- Visual consistency: The selected style suffix is appended to every prompt.
- Character consistency: If a main character appears in multiple scenes, the LLM is told to reuse the same character description.
- Structured output: JSON-only output makes the app easier to parse and less likely to break on extra prose.

### Style Suffixes

Each dropdown option maps to a style suffix. For example, cinematic and corporate styles use photorealistic language, while oil painting and digital art intentionally use painterly or illustrative terms.

For photorealistic styles, the prompt discourages words like `illustration`, `artwork`, `render`, and `cartoon`. This helps prevent image models from drifting into a stylized look when the user expects realistic frames.

### Negative Prompts

Both Cloudflare and Pollinations paths include negative prompts. These discourage common image artifacts:

- Blurry or low-quality output
- Distorted faces
- Extra fingers or limbs
- Watermarks
- Text artifacts
- Cropping problems
- Overexposure or flat lighting

### Reproducible Variation

Each scene uses a deterministic seed offset:

```python
seed = 42 + i * 7
```

This keeps reruns fairly stable while still giving each scene a different image.

## Troubleshooting

### `Groq API key not found`

Add `GROQ_API_KEY` to `.streamlit/secrets.toml`, or paste the key into the sidebar field at runtime.

### `Cloudflare returned HTTP 401`

Cloudflare rejected the API token. Create a new Workers AI API token and verify:

- The token value was copied correctly.
- The token is not a token name or token ID.
- The token is scoped to the account in `CLOUDFLARE_ACCOUNT_ID`.
- The token has Workers AI read and edit access.
- The value in `secrets.toml` does not include `Bearer `.

### Images are unavailable

Check the error shown under the image placeholder. Common causes:

- Cloudflare token is invalid.
- Cloudflare account ID does not match the token.
- The selected model is unavailable on your account.
- The image provider is temporarily unavailable.
- Network access is blocked.

### The LLM returned malformed JSON

Try a shorter or clearer narrative. The app expects Groq to return a JSON array only. If the model includes extra prose or malformed JSON, the app stops and asks you to retry.

## Security Notes

- Never commit `.streamlit/secrets.toml`.
- Rotate any API key that has been pasted into chat, screenshots, public repos, or logs.
- Keep only placeholder values in `.streamlit/secrets.toml.example`.
- Prefer account-scoped Cloudflare tokens over global API keys.

## Development

Run a syntax check:

```bash
python -m py_compile app.py
```

Run the app:

```bash
streamlit run app.py
```
