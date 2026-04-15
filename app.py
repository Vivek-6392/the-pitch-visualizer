import streamlit as st
import requests
import json
import time
from urllib.parse import quote
from groq import Groq

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Pitch Visualizer",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@700;900&family=DM+Sans:wght@300;400;500&display=swap');

:root {
    --bg: #0a0a0f;
    --surface: #13131a;
    --border: #1e1e2e;
    --accent: #e8c547;
    --accent2: #ff6b6b;
    --text: #f0f0f0;
    --muted: #888;
}

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
    background-color: var(--bg);
    color: var(--text);
}

.main { background: var(--bg); }
.block-container { padding: 2rem 3rem; max-width: 1400px; }

h1 {
    font-family: 'Playfair Display', serif;
    font-size: 3.5rem !important;
    font-weight: 900;
    background: linear-gradient(135deg, #e8c547, #ff9f43);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    line-height: 1.1;
    margin-bottom: 0.25rem !important;
}

.subtitle {
    color: var(--muted);
    font-size: 1.1rem;
    font-weight: 300;
    margin-bottom: 2.5rem;
    letter-spacing: 0.03em;
}

/* Text area */
textarea {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 12px !important;
    color: var(--text) !important;
    font-family: 'DM Sans', sans-serif !important;
    font-size: 1rem !important;
    transition: border-color 0.2s;
}
textarea:focus { border-color: var(--accent) !important; }

/* Selectbox */
.stSelectbox > div > div {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 10px !important;
    color: var(--text) !important;
}

/* Primary button */
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #e8c547, #ff9f43) !important;
    color: #0a0a0f !important;
    font-weight: 700 !important;
    font-family: 'DM Sans', sans-serif !important;
    font-size: 1rem !important;
    border: none !important;
    border-radius: 10px !important;
    padding: 0.65rem 1.5rem !important;
    transition: transform 0.15s, box-shadow 0.15s !important;
    letter-spacing: 0.02em;
}
.stButton > button[kind="primary"]:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 8px 24px rgba(232,197,71,0.35) !important;
}

/* Scene cards */
.scene-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 16px;
    overflow: hidden;
    transition: transform 0.2s, box-shadow 0.2s;
    height: 100%;
}
.scene-card:hover {
    transform: translateY(-4px);
    box-shadow: 0 12px 32px rgba(0,0,0,0.4);
}
.scene-badge {
    display: inline-block;
    background: linear-gradient(135deg, #e8c547, #ff9f43);
    color: #0a0a0f;
    font-weight: 700;
    font-size: 0.75rem;
    padding: 0.2rem 0.65rem;
    border-radius: 20px;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    margin-bottom: 0.6rem;
}
.scene-text {
    font-size: 0.92rem;
    color: #ccc;
    line-height: 1.6;
    font-style: italic;
    padding: 0.75rem 1rem 1rem;
    border-top: 1px solid var(--border);
}
.scene-label {
    padding: 0.75rem 1rem 0.5rem;
}
.prompt-pill {
    background: rgba(232,197,71,0.08);
    border: 1px solid rgba(232,197,71,0.2);
    border-radius: 8px;
    padding: 0.65rem 0.9rem;
    font-size: 0.8rem;
    color: #aaa;
    margin: 0 1rem 1rem;
    line-height: 1.5;
}

/* Divider */
.fancy-divider {
    height: 1px;
    background: linear-gradient(90deg, transparent, var(--accent), transparent);
    margin: 2.5rem 0;
    opacity: 0.4;
}

/* Section heading */
.section-heading {
    font-family: 'Playfair Display', serif;
    font-size: 1.8rem;
    font-weight: 700;
    color: var(--text);
    margin-bottom: 1.5rem;
}

/* Spinner override */
.stSpinner > div { border-top-color: var(--accent) !important; }

/* Expander */
.streamlit-expanderHeader {
    background: var(--surface) !important;
    border-radius: 8px !important;
    color: var(--muted) !important;
    font-size: 0.85rem !important;
}

/* Label */
label { color: #aaa !important; font-size: 0.9rem !important; }

/* Alert */
.stAlert { border-radius: 10px !important; }

/* Hide hamburger / footer */
#MainMenu, footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)


# ── Groq helpers ──────────────────────────────────────────────────────────────
def get_client():
    try:
        api_key = st.secrets["GROQ_API_KEY"]
    except Exception:
        api_key = st.session_state.get("groq_api_key", "")
    if not api_key:
        st.error("⚠️  Groq API key not found. Add it in `.streamlit/secrets.toml` or enter it in the sidebar.")
        st.stop()
    return Groq(api_key=api_key)


def segment_and_generate_prompts(text: str, style_suffix: str) -> list[dict]:
    """
    Uses Groq (LLaMA-3) to:
      1. Segment the narrative into 3-5 meaningful scenes
      2. Craft a rich, detailed visual prompt for each scene
    Returns a list of {"scene_number", "scene_text", "visual_prompt"} dicts.
    """
    client = get_client()

    system_prompt = f"""You are an award-winning cinematographer and visual director who transforms narratives into breathtaking storyboards.

Given a narrative, you must:
1. Intelligently break it into 3 to 5 distinct, meaningful scenes (not just sentence splits).
2. For each scene, craft a rich, **highly detailed** visual prompt for an AI image generator.

Rules for visual prompts — CRITICAL for image quality:
- Be EXTREMELY specific: describe exact setting, time of day, lighting (type, direction, color temperature), mood, character appearance, colors, and camera composition.
- Add precise cinematic direction: e.g., "golden-hour rim light", "shallow DOF with f/1.8 bokeh", "symmetrical wide-angle establishing shot", "low-angle hero shot".
- Describe textures, materials, and atmosphere: "worn leather briefcase", "morning fog rolling over cobblestones", "steam rising from coffee cup".
- Include at least one strong foreground and background element for depth.
- Append this consistent style suffix to EVERY prompt for visual coherence: "{style_suffix}"
- If the style suffix contains "RAW photo" or "photorealistic", also add "shot on Canon EOS R5, natural skin texture, real photograph" and NEVER use words like "illustration", "artwork", "render", or "cartoon" anywhere in the prompt.
- Never start a prompt with "An image of" or "A photo of" — describe the scene directly as if painting it.
- Prompts must be 60–100 words for maximum detail.

IMPORTANT — Character Consistency:
- Identify and describe the main character ONCE (age, ethnicity, gender, hair, clothing, expression).
- Reuse that EXACT description verbatim in every scene they appear.

Respond ONLY with a valid JSON array. No preamble, no markdown fences.
Format:
[
  {{
    "scene_number": 1,
    "scene_text": "exact or paraphrased excerpt from the narrative",
    "visual_prompt": "detailed 60-100 word visual prompt here, {style_suffix}"
  }}
]"""

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Create a storyboard for this narrative:\n\n{text}"},
        ],
        temperature=0.75,
        max_tokens=2048,
    )

    raw = response.choices[0].message.content.strip()
    # Strip accidental markdown fences
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    scenes = json.loads(raw)
    return scenes


# ── Image generation ─────────────────────────────────────────────────────────
DEFAULT_CLOUDFLARE_IMAGE_MODEL = "@cf/stabilityai/stable-diffusion-xl-base-1.0"
CLOUDFLARE_NEGATIVE_PROMPT = (
    "blurry, low quality, distorted faces, deformed, extra fingers, extra limbs, "
    "watermark, text, signature, cropped, ugly, bad anatomy, jpeg artifacts, "
    "oversaturated, overexposed, flat lighting, cartoon, anime, illustration, "
    "digital art, comic, 3d render, painting, drawing, sketch, concept art, "
    "cel shading, toon shading, stylized, vector art, clip art"
)


def get_secret(name: str, default: str = "") -> str:
    try:
        return st.secrets.get(name, default)
    except Exception:
        return default


def normalize_cloudflare_token(token: str) -> str:
    token = token.strip()
    if token.lower().startswith("bearer "):
        return token[7:].strip()
    return token


def get_cloudflare_settings() -> dict:
    return {
        "account_id": get_secret("CLOUDFLARE_ACCOUNT_ID").strip(),
        "api_token": normalize_cloudflare_token(get_secret("CLOUDFLARE_API_TOKEN")),
        "model": get_secret("CLOUDFLARE_IMAGE_MODEL", DEFAULT_CLOUDFLARE_IMAGE_MODEL).strip(),
    }


def cloudflare_is_configured() -> bool:
    settings = get_cloudflare_settings()
    return bool(settings["account_id"] and settings["api_token"])


POLLINATIONS_NEGATIVE = (
    "blurry, low quality, distorted, deformed, ugly, bad anatomy, "
    "extra limbs, extra fingers, watermark, text, signature, cropped, "
    "out of frame, jpeg artifacts, oversaturated, overexposed"
)

def build_image_url(prompt: str, seed: int = 42, model: str = "flux") -> str:
    """
    Pollinations.ai: completely free, no auth required.
    Uses FLUX model at 1280×720 for significantly higher quality.
    Available models: flux (best), flux-realism, turbo
    """
    encoded = quote(prompt, safe="")
    neg_encoded = quote(POLLINATIONS_NEGATIVE, safe="")
    return (
        f"https://image.pollinations.ai/prompt/{encoded}"
        f"?model={model}&width=1280&height=720&seed={seed}"
        f"&nologo=true&enhance=true&negative={neg_encoded}"
    )


@st.cache_data(show_spinner=False, ttl=3600)
def fetch_pollinations_image(img_url: str, timeout: int = 120) -> bytes:
    response = requests.get(
        img_url,
        headers={"User-Agent": "PitchVisualizer/1.0"},
        timeout=timeout,
    )
    content_type = response.headers.get("content-type", "")

    if response.status_code != 200:
        raise RuntimeError(f"Pollinations returned HTTP {response.status_code}")

    if not content_type.startswith("image/"):
        raise RuntimeError(
            f"Pollinations returned {content_type or 'unknown content'} instead of an image"
        )

    return response.content


@st.cache_data(show_spinner=False, ttl=3600)
def generate_cloudflare_image(
    prompt: str,
    seed: int,
    account_id: str,
    _api_token: str,
    model: str = DEFAULT_CLOUDFLARE_IMAGE_MODEL,
) -> bytes:
    endpoint = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{model}"
    is_lightning = "lightning" in model.lower()
    payload = {
        "prompt": prompt,
        "negative_prompt": CLOUDFLARE_NEGATIVE_PROMPT,
        "width": 1024,
        "height": 768,
        "seed": seed,
        "num_steps": 4 if is_lightning else 20,  # Cloudflare hard cap is 20
        "guidance": 8.0,
    }

    response = requests.post(
        endpoint,
        headers={
            "Authorization": f"Bearer {_api_token}",
            "Accept": "image/png",
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=120,
    )
    content_type = response.headers.get("content-type", "")

    if response.status_code != 200:
        try:
            detail = response.json()
        except ValueError:
            detail = response.text[:300]
        hint = ""
        if response.status_code in (401, 403):
            hint = (
                " Cloudflare rejected the API token. Create a fresh Workers AI API token, "
                "paste only the token value into CLOUDFLARE_API_TOKEN, and make sure it is "
                "scoped to this account with Workers AI Read/Edit access."
            )
        raise RuntimeError(f"Cloudflare returned HTTP {response.status_code}: {detail}{hint}")

    if content_type.startswith("application/json"):
        detail = response.json()
        raise RuntimeError(f"Cloudflare returned JSON instead of an image: {detail}")

    if not content_type.startswith("image/"):
        raise RuntimeError(
            f"Cloudflare returned {content_type or 'unknown content'} instead of an image"
        )

    return response.content


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚙️ Configuration")
    manual_key = st.text_input(
        "Groq API Key (optional if set in secrets)",
        type="password",
        placeholder="gsk_...",
        help="Only needed if you haven't added it to .streamlit/secrets.toml",
    )
    if manual_key:
        st.session_state["groq_api_key"] = manual_key

    cloudflare_settings = get_cloudflare_settings()
    use_cloudflare = cloudflare_is_configured()

    if not use_cloudflare:
        st.markdown("**Pollinations Model**")
        pollinations_model = st.selectbox(
            "Image model",
            ["flux", "flux-realism", "turbo"],
            index=0,
            label_visibility="collapsed",
            help="flux = best quality (FLUX.1), flux-realism = photorealistic, turbo = fastest",
        )
        st.session_state["pollinations_model"] = pollinations_model
    else:
        st.session_state["pollinations_model"] = "flux"

    image_provider_name = (
        f"Cloudflare Workers AI `{cloudflare_settings['model']}`"
        if use_cloudflare
        else f"Pollinations.ai — `{st.session_state.get('pollinations_model', 'flux')}`"
    )

    st.markdown("---")
    st.markdown("**Model:** `llama-3.3-70b-versatile`")
    st.markdown(f"**Images:** {image_provider_name}")
    st.markdown("---")
    st.markdown("**How it works**")
    st.markdown(
        "1. Groq LLaMA-3 segments your text\n"
        "2. AI engineers a rich visual prompt per scene\n"
        "3. The configured image provider renders each image\n"
        "4. Storyboard displayed instantly"
    )


# ── Hero header ───────────────────────────────────────────────────────────────
st.markdown('<h1>The Pitch Visualizer</h1>', unsafe_allow_html=True)
st.markdown(
    '<p class="subtitle">Transform your narrative into a cinematic storyboard — powered by Groq LLaMA-3</p>',
    unsafe_allow_html=True,
)

# ── Input section ─────────────────────────────────────────────────────────────
STYLE_MAP = {
    "🎬 Cinematic":     "RAW photo, cinematic photography, anamorphic lens, dramatic lighting, photorealistic, hyperrealistic, 8k uhd, not cartoon, not illustration",
    "🎨 Digital Art":   "digital concept art, vivid colors, artstation trending, hyper-detailed illustration, sharp lines, professional digital painting",
    "🏢 Corporate":     "RAW photo, professional business photography, clean modern office, bright natural light, editorial, photorealistic, not cartoon",
    "🖼️ Oil Painting":  "oil painting on canvas, impressionist brushstrokes, rich impasto texture, museum quality, old masters style, dramatic chiaroscuro",
    "🌌 Sci-Fi":        "sci-fi concept art, futuristic, neon-lit, high tech environment, unreal engine render, hyperdetailed, volumetric lighting",
    "📸 Film Noir":     "RAW photo, black and white film noir photography, high contrast shadows, moody atmosphere, 1950s style, photorealistic, not cartoon",
}

col_input, col_style = st.columns([3, 1])
with col_input:
    narrative = st.text_area(
        "Your narrative",
        placeholder=(
            "Paste your customer success story, sales pitch, or any narrative here...\n\n"
            "Example: Sarah's small bakery was drowning in manual order tracking. "
            "She discovered our platform on a Tuesday morning. Within one hour, "
            "her entire workflow was automated. By Friday, she had taken on three new wholesale clients."
        ),
        height=160,
        label_visibility="collapsed",
    )

with col_style:
    st.markdown("<br>", unsafe_allow_html=True)
    style_choice = st.selectbox("Visual style", list(STYLE_MAP.keys()), label_visibility="visible")
    st.markdown("<br>", unsafe_allow_html=True)
    generate = st.button("🎨 Generate Storyboard", type="primary", use_container_width=True)

# ── Generation flow ───────────────────────────────────────────────────────────
if generate:
    if not narrative.strip():
        st.warning("Please enter some narrative text first.")
        st.stop()

    style_suffix = STYLE_MAP[style_choice]

    # Step 1: LLM segmentation + prompt engineering
    with st.spinner("🧠 Groq is analysing your narrative and engineering visual prompts…"):
        try:
            scenes = segment_and_generate_prompts(narrative.strip(), style_suffix)
        except json.JSONDecodeError:
            st.error("The LLM returned malformed JSON. Try rephrasing your narrative slightly.")
            st.stop()
        except Exception as e:
            st.error(f"Groq API error: {e}")
            st.stop()

    st.markdown('<div class="fancy-divider"></div>', unsafe_allow_html=True)
    st.markdown(f'<div class="section-heading">🎬 Your Storyboard &nbsp;<span style="font-size:1rem;color:#888;font-family:\'DM Sans\',sans-serif;font-weight:400">— {len(scenes)} scenes</span></div>', unsafe_allow_html=True)

    # Step 2: Render each scene with its image
    cols = st.columns(len(scenes))
    cloudflare_settings = get_cloudflare_settings()
    use_cloudflare = cloudflare_is_configured()
    image_provider = "Cloudflare Workers AI" if use_cloudflare else f"Pollinations.ai ({st.session_state.get('pollinations_model', 'flux')})"

    for i, (col, scene) in enumerate(zip(cols, scenes)):
        seed = 42 + i * 7
        img_url = None

        with col:
            st.markdown('<div class="scene-card">', unsafe_allow_html=True)

            # Fetch the image server-side so failures are visible in the app.
            with st.spinner(f"Rendering scene {i+1}…"):
                try:
                    if use_cloudflare:
                        image_bytes = generate_cloudflare_image(
                            scene["visual_prompt"],
                            seed,
                            cloudflare_settings["account_id"],
                            cloudflare_settings["api_token"],
                            cloudflare_settings["model"],
                        )
                    else:
                        pol_model = st.session_state.get("pollinations_model", "flux")
                        img_url = build_image_url(scene["visual_prompt"], seed=seed, model=pol_model)
                        image_bytes = fetch_pollinations_image(img_url)
                    st.image(image_bytes, use_container_width=True)
                except Exception as e:
                    st.markdown(
                        f'<div style="height:200px;background:#1a1a2e;display:flex;'
                        f'align-items:center;justify-content:center;color:#555;">'
                        f'Image unavailable</div>',
                        unsafe_allow_html=True,
                    )
                    st.error(f"Image request failed: {e}")
                    if img_url:
                        st.markdown(f"[Open generated image URL]({img_url})")

            st.markdown(
                f'<div class="scene-label">'
                f'<span class="scene-badge">Scene {scene.get("scene_number", i+1)}</span>'
                f'</div>',
                unsafe_allow_html=True,
            )
            st.markdown(
                f'<div class="scene-text">{scene["scene_text"]}</div>',
                unsafe_allow_html=True,
            )
            with st.expander("🔍 View AI Prompt"):
                st.markdown(
                    f'<div class="prompt-pill">{scene["visual_prompt"]}</div>',
                    unsafe_allow_html=True,
                )
            st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="fancy-divider"></div>', unsafe_allow_html=True)
    st.success(f"✅ Storyboard complete — {len(scenes)} scenes generated using Groq LLaMA-3 + {image_provider}")