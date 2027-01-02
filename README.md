# VoxBridge AI

> Speak in your own language. Do business in the world's language.

VoxBridge AI helps Indian MSME owners turn a casual Hindi, Hinglish or English voice note into a professional English reply for WhatsApp, email or LinkedIn.

Built by **Team CoreX, JIIT Noida** for **OpenVerse '26**.

**Live demo:** https://voxbridge-ai-otmc.onrender.com/

## The problem
Many MSME owners know their business well but lose time and opportunities because writing quick, professional English replies is hard.

## How it works
1. Speak a note (Chrome voice input) or type it.
2. Pick the channel: WhatsApp, Email or LinkedIn.
3. The app picks the 3 closest examples from our dataset by word overlap and gives them to a language model as style examples.
4. The model drafts a professional English reply.
5. If a price, rate, discount, contract or percentage is mentioned, the app shows a warning.
6. The owner reviews, approves and copies the reply.

## Tech stack
| Part | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python (standard library only) |
| Voice input | Web Speech API (Chrome) |
| AI | OpenAI-compatible chat completions API |
| Dataset | CSV prepared on Adaption Labs |

## Files
- `app.py`: server, example matching and approval check
- `index.html`: web page
- `adapted.csv`: Hinglish business voice-reply dataset

## Run it
```bash
export LLM_URL="https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
export LLM_KEY="api key"
export LLM_MODEL="gemini-3.5-flash-lite"
python3 app.py
```
On Windows PowerShell, set variables like `$env:LLM_KEY="<your key>"` and run `python app.py`.

Then open port 8000. Never commit your API key.

## Dataset
200 Hinglish business voice-reply examples. Adaption quality score: 6.8 (grade C). This rates the data, not the performance of the app. No model was trained or fine-tuned.

## Status
**Prototype:** voice or text input, channel selection, AI reply drafting, approval warning and copy.

**Planned:** business memory, email and LinkedIn integrations, follow-ups, freelancer escalation and more Indian languages.
