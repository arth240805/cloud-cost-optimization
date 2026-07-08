# Import system modules for path management, subprocess execution, timing, and network socket checking
import sys, os, subprocess, time, socket

# Set up a log file to capture all output from this launcher script
log_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "launch_log.txt")
sys.stdout = open(log_file, "w", buffering=1)
sys.stderr = sys.stdout

# Print a decorative header indicating the application is starting
print("=" * 55 + "\n  Cloud Cost Optimization Dashboard\n" + "=" * 55)

# Attempt to import all required third-party and project-specific modules, printing their versions
try:
    import streamlit, pandas, numpy, plotly, sklearn
    from app.data_generator import generate_daily_costs, PROVIDERS
    print(f"[OK] Modules: streamlit {streamlit.__version__}, pandas {pandas.__version__}, numpy {numpy.__version__}, plotly {plotly.__version__}")
except Exception as e:
    # If any import fails, display the error and exit with installation instructions
    print(f"[ERROR] {e}\nTry: pip install -r requirements.txt"); sys.exit(1)

# Define the port number for the Streamlit dashboard server
p = 8501

# Launch the Streamlit dashboard as a subprocess with line-buffered output capture
proc = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app/dashboard.py", f"--server.port={p}"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
print(f"Dashboard starting on http://localhost:{p}")

# Poll the server port up to 30 times (with 0.5s delay) to check when it's ready
for _ in range(30):
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM); s.settimeout(0.5)
        if s.connect_ex(("127.0.0.1", p)) == 0: s.close(); break
        s.close()
    except: pass
    time.sleep(0.5)

# Notify the user that the dashboard is ready
print(f"\nDashboard running at: http://localhost:{p} (Ctrl+C to stop)\n")

# Continuously print the subprocess output until the user presses Ctrl+C to terminate
try:
    for line in proc.stdout: print(line, end="")
except KeyboardInterrupt:
    # Gracefully terminate the Streamlit process on keyboard interrupt
    print("\nStopping..."); proc.terminate(); proc.wait(); print("Dashboard stopped.")