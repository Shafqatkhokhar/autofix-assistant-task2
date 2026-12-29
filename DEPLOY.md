# Putting the assistant online (Streamlit Community Cloud, free)

You need a GitHub account with this repository (public) and a Groq API key from console.groq.com.

1. Go to https://share.streamlit.io and sign in with GitHub.
2. Choose **Create app**, then deploy from GitHub.
3. Repository: `Shafqatkhokhar/autofix-assistant-task2`, branch: `main`, main file: `app.py`.
4. Open **Advanced settings**. Pick Python 3.13 and paste this into **Secrets**, with your own key:

   ```
   GROQ_API_KEY = "your-key"
   ```

5. Press **Deploy**, then ask a test question:
   "How much does cabin filter replacement cost on a 2022 Toyota Corolla?" The answer should include 47.

Never put the key in a file in this repository.

## Run it on your own PC (PowerShell)

```
pip install -r requirements.txt
$env:GROQ_API_KEY="your-key"
streamlit run app.py
```

## If something goes wrong

- "Assistant is unavailable": check the key in the app's secrets and Groq's free request limits, then the app logs.
- App is asleep: free apps sleep when unused. Press the button on the page to wake it.
- Every visitor uses the same key, so heavy use can reach the free daily limit.

## Which model the web page uses

app.py uses Groq by default, so it needs GROQ_API_KEY, even on your own PC. The command-line assistant.py uses the local model by default. To run the web page with Ollama instead, set $env:MODEL_PROVIDER="local" before streamlit run app.py.
