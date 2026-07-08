# Import system modules for path management, subprocess execution, browser control, timing, and network socket checking
import sys, os, subprocess, webbrowser, time, socket

# Add the project root directory to Python's module search path so imports work correctly
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Print a decorative header indicating the application is starting
print("=" * 55 + "\n  Cloud Cost Optimization Dashboard\n" + "=" * 55)

# Attempt to import all required third-party and project-specific modules
try:
    import streamlit, pandas, numpy, plotly, sklearn
    from app.data_generator import generate_daily_costs, PROVIDERS
    print("[OK] All modules imported")
except Exception as e:
    # If any import fails, display the error and exit with installation instructions
    print(f"[ERROR] {e}\nTry: pip install -r requirements.txt"); sys.exit(1)

# Define the port number for the Streamlit dashboard server
p = 8501

# Launch the Streamlit dashboard as a subprocess, capturing its stdout for live output display
proc = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app/dashboard.py", f"--server.port={p}"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

# Poll the server port up to 30 times (with 0.5s delay) to check when it's ready
for _ in range(30):
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(0.5)
        if s.connect_ex(("127.0.0.1", p)) == 0: s.close(); break
        s.close()
    except: pass
    time.sleep(0.5)

# Open the user's default web browser to the dashboard URL once the server is ready
webbrowser.open(f"http://localhost:{p}")
print(f"Dashboard running at: http://localhost:{p} (Ctrl+C to stop)")

# Continuously print the subprocess output until the user presses Ctrl+C to terminate
try:
    for line in proc.stdout: print(line, end="")
except KeyboardInterrupt:
    # Gracefully terminate the Streamlit process on keyboard interrupt
    print("\nStopping..."); proc.terminate(); proc.wait()