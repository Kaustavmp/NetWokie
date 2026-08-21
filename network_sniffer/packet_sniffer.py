import time

from capture import LiveCapture, WiFiTelemetrySource, _select_wifi_interface

class NetworkSniffer:
    def __init__(self):
        self.capture = LiveCapture()
        self.telemetry = WiFiTelemetrySource()
        self.is_sniffing = False
        self.capture_mode = "idle"
        self.capture_interface = None
        self.last_error = None

    def start_sniffing(self, interface=None):
        self.is_sniffing = True
        chosen_interface = _select_wifi_interface(interface)
        self.capture_interface = chosen_interface
        print(f"Starting background packet sniffer on interface: {chosen_interface if chosen_interface else 'Default'}...")
        try:
            self.capture.start_capture(chosen_interface)
            self.capture_mode = "packet_capture"
            self.last_error = None
            print("Raw packet capture is active.")
        except Exception as exc:
            self.capture_mode = "wifi_telemetry"
            self.last_error = str(exc)
            self.telemetry.start(chosen_interface)
            print(
                "Packet sniffing could not start, so NetWokie AI switched to WiFi telemetry fallback. "
                f"Details: {exc}"
            )
            print("WiFi telemetry mode will keep serving live network data over the local network.")

    def stop_sniffing(self):
        self.is_sniffing = False
        print("Stopping background packet sniffer...")
        self.capture.stop_capture()
        self.telemetry.stop()
        self.capture_mode = "idle"

    def get_latest_features(self):
        features = self.capture.get_latest_features()
        if features:
            return features

        telemetry_features = self.telemetry.get_latest_features()
        if telemetry_features:
            self.capture_mode = "wifi_telemetry"
            return telemetry_features

        return features

    def arp_scan(self, subnet="192.168.1.0/24"):
        arp_devices = self.capture.arp_scan(subnet)
        if arp_devices:
            return arp_devices
        return self.telemetry.arp_scan(subnet)

    def clear_stale_flows(self, timeout_seconds=60):
        """Removes devices that haven't sent a packet recently"""
        if self.capture_mode == "packet_capture":
            self.capture.clear_stale_flows(timeout_seconds=timeout_seconds)

    def get_status(self):
        capture_status = {
            "mode": self.capture_mode,
            "interface": self.capture_interface,
            "running": self.is_sniffing,
            "last_error": self.last_error,
        }

        if self.capture_mode == "wifi_telemetry":
            capture_status.update(self.telemetry.status())

        return capture_status

if __name__ == "__main__":
    sniffer = NetworkSniffer()
    try:
        sniffer.start_sniffing()
        print("Listening for 10 seconds...")
        for i in range(10):
            time.sleep(1)
            print(f"Capture mode: {sniffer.get_status()['mode']}")
            
        print("\nCaptured Features:")
        for feat in sniffer.get_latest_features():
            print(f"IP: {feat['ip']} - Size: {feat['packet_size']:.2f}, Rate: {feat['packet_rate']:.2f} p/s, Dur: {feat['flow_duration']:.2f}s, Prot: {feat['protocol']}")
            
    except KeyboardInterrupt:
        pass
    finally:
        sniffer.stop_sniffing()
