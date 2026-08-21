import os
import sys
import time
import threading

# Add the project root to sys.path so modules can import each other
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.append(BASE_DIR)

from network_sniffer.packet_sniffer import NetworkSniffer
from api_server import app


def ensure_runtime_artifacts():
    required = [
        os.path.join(BASE_DIR, "datasets", "dataset_1.csv"),
        os.path.join(BASE_DIR, "datasets", "dataset_2.csv"),
        os.path.join(BASE_DIR, "datasets", "scaler.pkl"),
        os.path.join(BASE_DIR, "datasets", "label_encoder.pkl"),
        os.path.join(BASE_DIR, "ml_models", "device_classifier.pkl"),
        os.path.join(BASE_DIR, "ml_models", "ensemble_artifacts", "metadata.json"),
    ]

    if all(os.path.exists(path) for path in required):
        return

    print("Missing runtime training artifacts; generating demo dataset and retraining models...")
    try:
        from data_pipeline.generate_sample_dataset import main as generate_dataset
        from ml_models.train_model import train as train_device_model
        from ml_models.train_ensemble import main as train_ensemble_main

        generate_dataset()
        train_device_model()
        train_ensemble_main()
        print("Runtime artifacts are ready.")
    except Exception as exc:
        print(f"Failed to bootstrap runtime artifacts: {exc}")
        raise


def start_api(sniffer):
    # Inject sniffer instance into Flask API
    app.sniffer_instance = sniffer
    app.start_socket_broadcasts()
    print("Starting Flask API server on http://localhost:5000")
    # Turn off reloader to avoid double initialization in threads
    app.socketio.run(
        app.app,
        host="0.0.0.0",
        port=5000,
        debug=False,
        use_reloader=False,
        allow_unsafe_werkzeug=True,
    )

def main():
    ensure_runtime_artifacts()

    print("=========================================")
    print("       NetWokie AI System Starter       ")
    print("=========================================")
    
    # 1. Initialize Network Sniffer
    sniffer = NetworkSniffer()
    capture_iface = os.getenv("NETWOKIE_CAPTURE_IFACE")
    sniffer.start_sniffing(capture_iface)
    
    # 2. Start API Server in a separate thread
    api_thread = threading.Thread(target=start_api, args=(sniffer,), daemon=True)
    api_thread.start()
    
    print("\nNetWokie AI is now active!")
    print("Access the dashboard at: http://localhost:5000")
    print(f"Capture mode: {sniffer.get_status().get('mode', 'unknown')}")
    print("Press Ctrl+C to stop.")
    
    # Auto-open browser
    import webbrowser
    threading.Timer(1.5, lambda: webbrowser.open("http://localhost:5000")).start()
    
    try:
        while True:
            # Regularly clear stale flows
            sniffer.clear_stale_flows(timeout_seconds=60)
            time.sleep(10)
    except KeyboardInterrupt:
        print("\nStopping NetWokie AI...")
    finally:
        sniffer.stop_sniffing()
        print("Shutdown complete.")

if __name__ == "__main__":
    main()
