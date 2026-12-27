"""Start the local app and open its browser after readiness."""
from threading import Thread
import urllib.request, time, webbrowser
import uvicorn
def open_when_ready():
    for _ in range(90):
        try:
            with urllib.request.urlopen("http://127.0.0.1:8765/api/state",timeout=1) as response:
                if response.status==200:
                    webbrowser.open("http://127.0.0.1:8765")
                    return
        except Exception: time.sleep(1)
if __name__=="__main__":
    Thread(target=open_when_ready,daemon=True).start()
    uvicorn.run("voice_agent.web:app",host="127.0.0.1",port=8765)
