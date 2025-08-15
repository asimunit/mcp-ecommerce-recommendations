#!/usr/bin/env python3
"""
PostgreSQL Setup and Troubleshooting Guide
This script helps diagnose and fix PostgreSQL connection issues.
"""

import sys
import os
import subprocess
import platform
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


def check_postgresql_status():
    """Check if PostgreSQL is running"""
    print("🔍 Checking PostgreSQL status...")

    system = platform.system().lower()

    try:
        if system == "windows":
            # Windows - check service
            result = subprocess.run(['sc', 'query', 'postgresql'],
                                    capture_output=True, text=True)
            if "RUNNING" in result.stdout:
                print("✅ PostgreSQL service is running on Windows")
                return True
            else:
                print("❌ PostgreSQL service is not running on Windows")
                return False

        elif system == "darwin":  # macOS
            # macOS - check with brew or pg_ctl
            result = subprocess.run(['brew', 'services', 'list'],
                                    capture_output=True, text=True)
            if "postgresql" in result.stdout and "started" in result.stdout:
                print("✅ PostgreSQL is running on macOS (via Homebrew)")
                return True
            else:
                print("❌ PostgreSQL is not running on macOS")
                return False

        else:  # Linux
            # Linux - check systemctl
            result = subprocess.run(['systemctl', 'is-active', 'postgresql'],
                                    capture_output=True, text=True)
            if result.stdout.strip() == "active":
                print("✅ PostgreSQL is running on Linux")
                return True
            else:
                print("❌ PostgreSQL is not running on Linux")
                return False

    except Exception as e:
        print(f"⚠️ Could not check PostgreSQL status: {e}")
        return False


def start_postgresql():
    """Try to start PostgreSQL"""
    print("🚀 Attempting to start PostgreSQL...")

    system = platform.system().lower()

    try:
        if system == "windows":
            result = subprocess.run(['net', 'start', 'postgresql'],
                                    capture_output=True, text=True)
            if result.returncode == 0:
                print("✅ PostgreSQL started on Windows")
                return True

        elif system == "darwin":  # macOS
            result = subprocess.run(
                ['brew', 'services', 'start', 'postgresql'],
                capture_output=True, text=True)
            if result.returncode == 0:
                print("✅ PostgreSQL started on macOS")
                return True

        else:  # Linux
            result = subprocess.run(
                ['sudo', 'systemctl', 'start', 'postgresql'],
                capture_output=True, text=True)
            if result.returncode == 0:
                print("✅ PostgreSQL started on Linux")
                return True

        print("❌ Failed to start PostgreSQL")
        return False

    except Exception as e:
        print(f"❌ Error starting PostgreSQL: {e}")
        return False


def test_connection_with_credentials(host, port, user, password,
                                     database="postgres"):
    """Test PostgreSQL connection with given credentials"""
    try:
        import psycopg2

        conn = psycopg2.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database=database
        )
        conn.close()
        return True
    except psycopg2.OperationalError as e:
        if "password authentication failed" in str(e):
            return "auth_failed"
        elif "database" in str(e) and "does not exist" in str(e):
            return "db_not_exist"
        else:
            return str(e)
    except Exception as e:
        return str(e)


def find_working_credentials():
    """Try to find working PostgreSQL credentials"""
    print("🔍 Testing common PostgreSQL credentials...")

    # Common default credentials to try
    credentials_to_try = [
        ("localhost", 5432, "postgres", ""),  # No password
        ("localhost", 5432, "postgres", "postgres"),  # Default password
        ("localhost", 5432, "postgres", "password"),  # Common password
        ("localhost", 5432, "postgres", "admin"),  # Another common password
        ("localhost", 5432, os.getenv("USER", ""), ""),
        # Current user, no password
    ]

    for host, port, user, password in credentials_to_try:
        print(
            f"   Testing: {user}@{host}:{port} (password: {'***' if password else 'none'})")

        result = test_connection_with_credentials(host, port, user, password)

        if result == True:
            print(f"✅ SUCCESS! Working credentials found:")
            print(f"   Host: {host}")
            print(f"   Port: {port}")
            print(f"   User: {user}")
            print(f"   Password: {'***' if password else '(empty)'}")
            return (host, port, user, password)
        elif result == "auth_failed":
            print(f"   ❌ Authentication failed")
        elif result == "db_not_exist":
            print(f"   ⚠️ Database doesn't exist (but auth works)")
            return (host, port, user, password)
        else:
            print(f"   ❌ Connection failed: {result}")

    print("❌ No working credentials found")
    return None


def create_env_file(host, port, user, password):
    """Create or update .env file with working credentials"""
    try:
        env_path = Path(".env")

        # Read existing .env if it exists
        env_content = {}
        if env_path.exists():
            with open(env_path, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        env_content[key.strip()] = value.strip()

        # Update PostgreSQL credentials
        env_content.update({
            "POSTGRES_HOST": host,
            "POSTGRES_PORT": str(port),
            "POSTGRES_USER": user,
            "POSTGRES_PASSWORD": password,
            "POSTGRES_DB": "ecommerce_mcp"
        })

        # Write back to .env
        with open(env_path, 'w') as f:
            f.write("# E-commerce MCP Server Configuration\n")
            f.write("# Generated by PostgreSQL setup guide\n\n")

            f.write("# Database Configuration\n")
            f.write(
                f"POSTGRES_HOST={env_content.get('POSTGRES_HOST', host)}\n")
            f.write(
                f"POSTGRES_PORT={env_content.get('POSTGRES_PORT', port)}\n")
            f.write(
                f"POSTGRES_DB={env_content.get('POSTGRES_DB', 'ecommerce_mcp')}\n")
            f.write(
                f"POSTGRES_USER={env_content.get('POSTGRES_USER', user)}\n")
            f.write(
                f"POSTGRES_PASSWORD={env_content.get('POSTGRES_PASSWORD', password)}\n\n")

            # Add other common settings if they don't exist
            other_settings = {
                "ELASTICSEARCH_HOST": "localhost",
                "ELASTICSEARCH_PORT": "9200",
                "FAISS_INDEX_PATH": "./data/faiss_indexes/",
                "FAISS_DIMENSION": "384",
                "GEMINI_API_KEY": "your_gemini_api_key_here",
                "EMBEDDING_MODEL": "mixedbread-ai/mxbai-embed-large-v1",
                "API_HOST": "0.0.0.0",
                "API_PORT": "8000",
                "DEBUG": "true",
                "STREAMLIT_PORT": "8501",
                "LOG_LEVEL": "INFO",
                "LOG_FILE": "./logs/app.log"
            }

            for key, default_value in other_settings.items():
                if key not in env_content:
                    f.write(f"{key}={default_value}\n")

        print(f"✅ Updated .env file with working PostgreSQL credentials")
        return True

    except Exception as e:
        print(f"❌ Error creating .env file: {e}")
        return False


def reset_postgres_password():
    """Guide user through resetting PostgreSQL password"""
    print("\n🔧 PostgreSQL Password Reset Guide")
    print("=" * 50)

    system = platform.system().lower()

    if system == "windows":
        print("Windows PostgreSQL Password Reset:")
        print("1. Open Command Prompt as Administrator")
        print("2. Run: net stop postgresql")
        print(
            "3. Edit pg_hba.conf file (usually in PostgreSQL data directory)")
        print("4. Change 'md5' to 'trust' for local connections")
        print("5. Run: net start postgresql")
        print("6. Connect without password: psql -U postgres")
        print(
            "7. Change password: ALTER USER postgres PASSWORD 'newpassword';")
        print("8. Change pg_hba.conf back to 'md5'")
        print("9. Restart PostgreSQL")

    elif system == "darwin":
        print("macOS PostgreSQL Password Reset:")
        print("1. Stop PostgreSQL: brew services stop postgresql")
        print(
            "2. Start in single-user mode: postgres --single -D /usr/local/var/postgres postgres")
        print(
            "3. In the postgres shell, run: ALTER USER postgres PASSWORD 'newpassword';")
        print("4. Exit and restart: brew services start postgresql")
        print("\nOR try:")
        print("1. psql postgres")
        print("2. ALTER USER postgres PASSWORD 'newpassword';")

    else:  # Linux
        print("Linux PostgreSQL Password Reset:")
        print("1. Switch to postgres user: sudo -u postgres psql")
        print(
            "2. Change password: ALTER USER postgres PASSWORD 'newpassword';")
        print("3. Exit: \\q")
        print("\nOR edit authentication:")
        print(
            "1. Edit pg_hba.conf: sudo nano /etc/postgresql/*/main/pg_hba.conf")
        print("2. Change 'peer' to 'trust' for local connections")
        print("3. Restart: sudo systemctl restart postgresql")
        print("4. Connect: psql -U postgres")
        print("5. Set password: ALTER USER postgres PASSWORD 'newpassword';")


def install_postgresql_guide():
    """Guide user through PostgreSQL installation"""
    print("\n📦 PostgreSQL Installation Guide")
    print("=" * 50)

    system = platform.system().lower()

    if system == "windows":
        print("Windows PostgreSQL Installation:")
        print(
            "1. Download PostgreSQL from: https://www.postgresql.org/download/windows/")
        print("2. Run the installer")
        print("3. Remember the password you set for 'postgres' user")
        print("4. Default port is 5432")
        print("5. After installation, PostgreSQL should start automatically")

    elif system == "darwin":
        print("macOS PostgreSQL Installation:")
        print("Option 1 - Homebrew (Recommended):")
        print("  brew install postgresql")
        print("  brew services start postgresql")
        print("\nOption 2 - Official installer:")
        print("  Download from: https://www.postgresql.org/download/macosx/")

    else:  # Linux
        print("Linux PostgreSQL Installation:")
        print("Ubuntu/Debian:")
        print("  sudo apt update")
        print("  sudo apt install postgresql postgresql-contrib")
        print("  sudo systemctl start postgresql")
        print("  sudo systemctl enable postgresql")
        print("\nCentOS/RHEL:")
        print("  sudo yum install postgresql-server postgresql-contrib")
        print("  sudo postgresql-setup initdb")
        print("  sudo systemctl start postgresql")


def main():
    """Main PostgreSQL setup and troubleshooting function"""
    print("🐘 PostgreSQL Setup & Troubleshooting Guide")
    print("=" * 60)

    # Step 1: Check if PostgreSQL is running
    is_running = check_postgresql_status()

    if not is_running:
        print("\n🚀 PostgreSQL is not running. Trying to start it...")
        started = start_postgresql()

        if not started:
            print("\n📦 PostgreSQL might not be installed.")
            install_postgresql_guide()

            install_now = input(
                "\nWould you like installation instructions? (y/N): ")
            if install_now.lower() == 'y':
                install_postgresql_guide()

            return 1

    # Step 2: Test connection credentials
    print("\n🔐 Testing PostgreSQL connection credentials...")

    working_creds = find_working_credentials()

    if working_creds:
        host, port, user, password = working_creds

        # Update .env file
        env_updated = create_env_file(host, port, user, password)

        if env_updated:
            print("\n✅ SUCCESS! PostgreSQL connection is working!")
            print("🔄 You can now run: python run.py setup-db")
            return 0
        else:
            print("\n⚠️ Connection works but couldn't update .env file")
            print("Please manually update your .env file with:")
            print(f"POSTGRES_HOST={host}")
            print(f"POSTGRES_PORT={port}")
            print(f"POSTGRES_USER={user}")
            print(f"POSTGRES_PASSWORD={password}")
            return 1

    else:
        print("\n❌ Could not find working PostgreSQL credentials")
        print("\n🔧 Options to fix this:")
        print("1. Reset PostgreSQL password")
        print("2. Check if PostgreSQL is properly installed")
        print("3. Verify PostgreSQL service is running")

        reset_guide = input("\nShow password reset guide? (y/N): ")
        if reset_guide.lower() == 'y':
            reset_postgres_password()

        return 1


if __name__ == "__main__":
    sys.exit(main())