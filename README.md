# VoxBridge AI

**Speak in your own language; do business in the world's language.**

VoxBridge AI helps Indian MSME owners turn a casual Hindi / Hinglish voice note into a professional English reply for WhatsApp, email or LinkedIn. Built for OpenVerse '26 by Team CoreX (JIIT Noida).

## How it works
1. Speak a note in Hindi or Hinglish (Chrome voice input), or type it.
2. Pick the channel: WhatsApp, Email or LinkedIn.
3. The app finds the 3 most similar examples in our Adaption-prepared dataset and uses them as style examples for the language model.
4. A professional English reply is drafted.
5. If the note or reply mentions price, discount, rate, contract or a percentage, the app shows a warning so the owner checks it before approving.
6. The owner approves and copies the reply.

## Files
- `app.py`: Python server (standard library only, no installs needed).
- `index.html`: the web page.
- `adapted.csv`: Hinglish business voice-reply dataset prepared and evaluated on Adaption.

## Run it
```
export LLM_URL="https://<provider>/v1/chat/completions"
export LLM_KEY="<your key>"
export LLM_MODEL="<model name>"
python app.py
```
Then open port 8000. Voice input needs Chrome; typing works everywhere.

Never commit your API key. Set the three variables in your host's settings (for example Render).

## Status
Working prototype: voice or text note to a drafted reply, with an approval warning. Planned: business memory, email and LinkedIn tone tuning, follow-ups and freelancer escalation.
