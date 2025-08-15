#!/usr/bin/env python3
"""
E-commerce MCP Server Runner
This script provides a unified way to run different components of the e-commerce MCP system.
"""

import asyncio
import sys
import os
import subprocess
import argparse
import signal
from concurrent.futures import ThreadPoolExecutor
import time
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from utils.logger import logger
from config.settings import settings


class ServiceManager:
    def __init__(self):
        self.processes = {}
        self.running = False

    def start_api_server(self):
        """Start the FastAPI server"""
        logger.info("Starting FastAPI server...")

        cmd = [
            sys.executable, "-m", "uvicorn",
            "api.main:app",
            "--host", settings.api_host,
            "--port", str(settings.api_port),
            "--reload" if settings.debug else "--no-reload",
            "--log-level", settings.log_level.lower()
        ]

        process = subprocess.Popen(cmd, cwd=project_root)
        self.processes['api'] = process
        logger.info(
            f"FastAPI server started on {settings.api_host}:{settings.api_port}")

        return process

    def start_streamlit_ui(self):
        """Start the Streamlit UI"""
        logger.info("Starting Streamlit UI...")

        cmd = [
            sys.executable, "-m", "streamlit", "run",
            "ui/streamlit_app.py",
            "--server.port", str(settings.streamlit_port),
            "--server.address", "0.0.0.0",
            "--browser.gatherUsageStats", "false"
        ]

        process = subprocess.Popen(cmd, cwd=project_root)
        self.processes['ui'] = process
        logger.info(f"Streamlit UI started on port {settings.streamlit_port}")

        return process

    def start_mcp_server(self):
        """Start the FastMCP server"""
        logger.info("Starting FastMCP server...")

        cmd = [
            sys.executable, "-c",
            (
                "import asyncio; "
                "from mcp_server.server import app, initialize_server; "
                "asyncio.run((lambda: initialize_server())()); "
                "app.run()"
            )
        ]

        process = subprocess.Popen(cmd, cwd=project_root)
        self.processes['mcp'] = process
        logger.info("FastMCP server started")

        return process

    def stop_all_services(self):
        """Stop all running services"""
        logger.info("Stopping all services...")

        for service, process in self.processes.items():
            if process and process.poll() is None:
                logger.info(f"Stopping {service} service...")
                process.terminate()

                # Wait for graceful shutdown
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    logger.warning(f"Force killing {service} service...")
                    process.kill()

        self.processes.clear()
        self.running = False
        logger.info("All services stopped")

    def signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"Received signal {signum}, shutting down...")
        self.stop_all_services()
        sys.exit(0)


async def setup_database():
    """Setup and initialize the database"""
    logger.info("Setting up database...")

    try:
        from database.init_db import setup_complete_database
        success = await setup_complete_database()

        if success:
            logger.info("Database setup completed successfully")
            return True
        else:
            logger.error("Database setup failed")
            return False
    except Exception as e:
        logger.error(f"Error setting up database: {e}")
        return False


async def health_check():
    """Perform health check on all services"""
    logger.info("Performing health check...")

    try:
        import httpx

        # Check API server
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    f"http://{settings.api_host}:{settings.api_port}/health")
                if response.status_code == 200:
                    logger.info("✅ API server is healthy")
                else:
                    logger.warning(
                        f"⚠️ API server returned status {response.status_code}")
            except Exception as e:
                logger.error(f"❌ API server health check failed: {e}")

        logger.info("Health check completed")

    except Exception as e:
        logger.error(f"Error during health check: {e}")


def run_database_setup():
    """Run database setup"""
    try:
        asyncio.run(setup_database())
    except KeyboardInterrupt:
        logger.info("Database setup interrupted")
    except Exception as e:
        logger.error(f"Database setup error: {e}")
        sys.exit(1)


def run_api_only():
    """Run only the API server"""
    service_manager = ServiceManager()

    # Set up signal handlers
    signal.signal(signal.SIGINT, service_manager.signal_handler)
    signal.signal(signal.SIGTERM, service_manager.signal_handler)

    try:
        service_manager.start_api_server()
        service_manager.running = True

        logger.info("API server is running. Press Ctrl+C to stop.")

        # Keep the main process alive
        while service_manager.running:
            time.sleep(1)

            # Check if process is still running
            if service_manager.processes['api'].poll() is not None:
                logger.error("API server process died unexpectedly")
                break

    except KeyboardInterrupt:
        logger.info("Received interrupt signal")
    finally:
        service_manager.stop_all_services()


def run_ui_only():
    """Run only the Streamlit UI"""
    service_manager = ServiceManager()

    # Set up signal handlers
    signal.signal(signal.SIGINT, service_manager.signal_handler)
    signal.signal(signal.SIGTERM, service_manager.signal_handler)

    try:
        service_manager.start_streamlit_ui()
        service_manager.running = True

        logger.info("Streamlit UI is running. Press Ctrl+C to stop.")

        # Keep the main process alive
        while service_manager.running:
            time.sleep(1)

            # Check if process is still running
            if service_manager.processes['ui'].poll() is not None:
                logger.error("Streamlit UI process died unexpectedly")
                break

    except KeyboardInterrupt:
        logger.info("Received interrupt signal")
    finally:
        service_manager.stop_all_services()


def run_mcp_only():
    """Run only the MCP server"""
    service_manager = ServiceManager()

    # Set up signal handlers
    signal.signal(signal.SIGINT, service_manager.signal_handler)
    signal.signal(signal.SIGTERM, service_manager.signal_handler)

    try:
        service_manager.start_mcp_server()
        service_manager.running = True

        logger.info("MCP server is running. Press Ctrl+C to stop.")

        # Keep the main process alive
        while service_manager.running:
            time.sleep(1)

            # Check if process is still running
            if service_manager.processes['mcp'].poll() is not None:
                logger.error("MCP server process died unexpectedly")
                break

    except KeyboardInterrupt:
        logger.info("Received interrupt signal")
    finally:
        service_manager.stop_all_services()


def run_all_services():
    """Run all services together"""
    service_manager = ServiceManager()

    # Set up signal handlers
    signal.signal(signal.SIGINT, service_manager.signal_handler)
    signal.signal(signal.SIGTERM, service_manager.signal_handler)

    try:
        # Start all services
        service_manager.start_api_server()
        time.sleep(2)  # Give API server time to start

        service_manager.start_streamlit_ui()
        time.sleep(2)  # Give UI time to start

        service_manager.start_mcp_server()

        service_manager.running = True

        logger.info("All services are running:")
        logger.info(
            f"  - API Server: http://{settings.api_host}:{settings.api_port}")
        logger.info(
            f"  - Streamlit UI: http://localhost:{settings.streamlit_port}")
        logger.info(f"  - MCP Server: Running")
        logger.info("Press Ctrl+C to stop all services.")

        # Keep the main process alive and monitor services
        while service_manager.running:
            time.sleep(5)

            # Check if any process died
            for service, process in service_manager.processes.items():
                if process.poll() is not None:
                    logger.error(f"{service} process died unexpectedly")
                    service_manager.running = False
                    break

    except KeyboardInterrupt:
        logger.info("Received interrupt signal")
    finally:
        service_manager.stop_all_services()


def run_health_check():
    """Run health check"""
    try:
        asyncio.run(health_check())
    except KeyboardInterrupt:
        logger.info("Health check interrupted")
    except Exception as e:
        logger.error(f"Health check error: {e}")
        sys.exit(1)


def show_status():
    """Show system status"""
    logger.info("=== E-commerce MCP Server Status ===")
    logger.info(f"API Host: {settings.api_host}")
    logger.info(f"API Port: {settings.api_port}")
    logger.info(f"Streamlit Port: {settings.streamlit_port}")
    logger.info(f"Debug Mode: {settings.debug}")
    logger.info(f"Log Level: {settings.log_level}")
    logger.info(
        f"Database: {settings.postgres_host}:{settings.postgres_port}/{settings.postgres_db}")
    logger.info(f"Elasticsearch: {settings.elasticsearch_url}")
    logger.info(f"FAISS Index Path: {settings.faiss_index_path}")
    logger.info(f"Embedding Model: {settings.embedding_model}")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="E-commerce MCP Server Runner")
    parser.add_argument(
        "command",
        choices=[
            "all", "api", "ui", "mcp", "setup-db", "health", "status"
        ],
        help="Command to run"
    )
    parser.add_argument(
        "--reset-db",
        action="store_true",
        help="Reset database (WARNING: This will delete all data!)"
    )

    args = parser.parse_args()

    # Show startup banner
    print("=" * 60)
    print("🛍️  E-commerce Recommendation Engine MCP Server")
    print("=" * 60)

    if args.command == "setup-db":
        if args.reset_db:
            logger.warning("Resetting database - this will delete all data!")
            confirm = input("Are you sure? Type 'yes' to confirm: ")
            if confirm.lower() != 'yes':
                logger.info("Database reset cancelled")
                return

            from database.init_db import reset_database
            reset_database()

        run_database_setup()

    elif args.command == "api":
        run_api_only()

    elif args.command == "ui":
        run_ui_only()

    elif args.command == "mcp":
        run_mcp_only()

    elif args.command == "all":
        run_all_services()

    elif args.command == "health":
        run_health_check()

    elif args.command == "status":
        show_status()

    else:
        logger.error(f"Unknown command: {args.command}")
        sys.exit(1)


if __name__ == "__main__":
    main()