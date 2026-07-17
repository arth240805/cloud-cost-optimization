# Import system modules for path management, subprocess execution, browser control, timing, and network socket checking
import sys, os, subprocess, webbrowser, time, socket

# Add the project root directory to Python's module search path so imports work correctly
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Print a decorative header indicating the application is starting
print("=" * 55 + "\n  Cloud Cost Optimization Dashboard\n" + "=" * 55)

# Attempt to import all required third-party and project-specific modules
try:
    import streamlit, pandas, numpy, plotly, sklearn
    print("[OK] All modules imported")
except Exception as e:
    # If any import fails, display the error and exit with installation instructions
    print(f"[ERROR] {e}\nTry: pip install -r requirements.txt"); sys.exit(1)

# Define ports
BACKEND_PORT = 8000
DASHBOARD_PORT = 8501

# --- Start FastAPI Backend ---
print(f"\n[1/2] Starting FastAPI backend on port {BACKEND_PORT}...")
backend_proc = subprocess.Popen(
    [sys.executable, "-m", "uvicorn", "backend.main:app", f"--port={BACKEND_PORT}", "--host=127.0.0.1"],
    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
)

# Poll the backend port up to 20 times (with 0.5s delay) to check when it's ready
backend_ready = False
for _ in range(20):
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(0.5)
        if s.connect_ex(("127.0.0.1", BACKEND_PORT)) == 0:
            s.close()
            backend_ready = True
            break
        s.close()
    except:
        pass
    time.sleep(0.5)

if backend_ready:
    print(f"[OK] Backend running at: http://localhost:{BACKEND_PORT}")
    print(f"     API Docs: http://localhost:{BACKEND_PORT}/docs")
else:
    print("[WARN] Backend may not be ready yet. Check for errors above.")

# --- Start Streamlit Dashboard ---
print(f"\n[2/2] Starting Streamlit dashboard on port {DASHBOARD_PORT}...")
dashboard_proc = subprocess.Popen(
    [sys.executable, "-m", "streamlit", "run", "app/dashboard.py", f"--server.port={DASHBOARD_PORT}"],
    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
)

# Poll the dashboard port up to 30 times (with 0.5s delay) to check when it's ready
for _ in range(30):
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(0.5)
        if s.connect_ex(("127.0.0.1", DASHBOARD_PORT)) == 0:
            s.close()
            break
        s.close()
    except:
        pass
    time.sleep(0.5)

# Open the user's default web browser to the dashboard URL once the server is ready
webbrowser.open(f"http://localhost:{DASHBOARD_PORT}")
print(f"\n{'=' * 55}")
print(f"  Dashboard:  http://localhost:{DASHBOARD_PORT}")
print(f"  API:        http://localhost:{BACKEND_PORT}")
print(f"  API Docs:   http://localhost:{BACKEND_PORT}/docs")
print(f"{'=' * 55}")
print("Press Ctrl+C to stop all servers")

# Continuously print the subprocess output until the user presses Ctrl+C to terminate
try:
    # Print output from both processes
    import select
    while True:
        # Check backend output
        backend_line = backend_proc.stdout.readline()
        if backend_line:
            print(f"[Backend] {backend_line}", end="")
        
        # Check dashboard output
        dashboard_line = dashboard_proc.stdout.readline()
        if dashboard_line:
            print(f"[Dashboard] {dashboard_line}", end="")
        
        # If both processes are done, break
        if backend_proc.poll() is not None and dashboard_proc.poll() is not None:
            break
        
        # Small sleep to prevent busy waiting
        time.sleep(0.05)
except KeyboardInterrupt:
    # Gracefully terminate both processes on keyboard interrupt
    print("\n\nStopping all servers...")
    dashboard_proc.terminate()
    backend_proc.terminate()
    dashboard_proc.wait()
    backend_proc.wait()
    print("All servers stopped.")