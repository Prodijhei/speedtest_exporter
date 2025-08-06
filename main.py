from speedtest import Speedtest
from prometheus_client import start_http_server, Gauge
import time, signal, os, logging


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class SpeedtestExporter(Speedtest):

    def __init__(self):

        super().__init__()
        self.download_speed = Gauge('speedtest_download_speed_mbps', 'Download speed in Mbps')
        self.upload_speed = Gauge('speedtest_upload_speed_mbps', 'Upload speed in Mbps')
        self.latency = Gauge('speedtest_ping_ms', 'Ping in milliseconds')
        

    def run_speedtest(self):
        
        try:
            server = self.get_best_server()
            dl_speed = self.download()/1_000_000
            ul_speed = self.upload()/1_000_000
            ping_ms = server['latency']


            self.download_speed.set(dl_speed)
            self.upload_speed.set(ul_speed)
            self.latency.set(ping_ms)

        except Exception as e:
            print(f"Error running speedtest: {e}")

    def to_dict(self):
        return {
            'download_speed': self.download_speed,
            'upload_speed': self.upload_speed,
            'latency': self.latency,
        }

class GracefulKiller:
    kill_now = False
    def __init__(self):
        signal.signal(signal.SIGINT, self._handle_signal)
        signal.signal(signal.SIGTERM, self._handle_signal)

    def _handle_signal(self, signum, frame):
        print(f"Received signal {signum}, shutting down gracefully...")
        self.kill_now = True

def main():
    port = int(os.getenv('PROMETHEUS_PORT', 8001))
    interval = int(os.getenv('SPEEDTEST_INTERVAL', 300))

    try:
        start_http_server(port)
        logger.info(f"Prometheus metrics server started on port {port}")
        logger.info(f"Metrics available at: http://0.0.0.0:{port}/metrics")
    except Exception as e:
        logger.error(f"Failed to start metrics server: {e}")
        sys.exit(1)
    
    # Create speedtest exporter
    exporter = SpeedtestExporter()
    
    # Setup graceful shutdown
    killer = GracefulKiller()
    
    logger.info(f"Starting speedtest loop with {interval}s interval")
    
    # Run initial speedtest
    exporter.run_speedtest()
    
    # Main loop
    while not killer.kill_now:
        try:
            logger.info(f"Sleeping for {interval} seconds...")
            for _ in range(interval):
                if killer.kill_now:
                    break
                time.sleep(1)
            
            if not killer.kill_now:
                exporter.run_speedtest()
                
        except Exception as e:
            logger.error(f)
    
    logger.info("Speedtest exporter stopped")


if __name__ == "__main__":
    main()