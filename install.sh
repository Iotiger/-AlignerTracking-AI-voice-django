#!/bin/bash

# Smart Garden Protector Installation Script
# This script installs and configures the Smart Garden Protector system on Raspberry Pi

set -e  # Exit on any error

echo "🌱 Smart Garden Protector Installation Script"
echo "=============================================="

# Check if running on Raspberry Pi
if ! grep -q "Raspberry Pi" /proc/cpuinfo 2>/dev/null; then
    echo "⚠️  Warning: This script is designed for Raspberry Pi. Continuing anyway..."
fi

# Check if running as root
if [ "$EUID" -eq 0 ]; then
    echo "❌ Please do not run this script as root. Use a regular user with sudo privileges."
    exit 1
fi

# Update system packages
echo "📦 Updating system packages..."
sudo apt update && sudo apt upgrade -y

# Install system dependencies
echo "🔧 Installing system dependencies..."
sudo apt install -y \
    python3 \
    python3-pip \
    python3-venv \
    python3-dev \
    libopencv-dev \
    python3-opencv \
    git \
    vim \
    htop \
    iotop \
    sqlite3 \
    nginx \
    supervisor \
    ufw

# Install Python GPIO library
echo "🔌 Installing GPIO library..."
sudo apt install -y python3-rpi.gpio

# Create project directory
PROJECT_DIR="/home/$USER/smart_garden_protector"
echo "📁 Creating project directory: $PROJECT_DIR"
mkdir -p "$PROJECT_DIR"
cd "$PROJECT_DIR"

# Create virtual environment
echo "🐍 Creating Python virtual environment..."
python3 -m venv venv
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install Python dependencies
echo "📚 Installing Python dependencies..."
pip install -r requirements.txt

# Create necessary directories
echo "📂 Creating project directories..."
mkdir -p data/images/detections
mkdir -p data/images/spray_events
mkdir -p data/images/calibration
mkdir -p data/images/archive
mkdir -p logs
mkdir -p models
mkdir -p templates

# Set up permissions
echo "🔐 Setting up permissions..."
chmod +x main.py
chmod 755 data logs models templates

# Create systemd service file
echo "⚙️  Creating systemd service..."
sudo tee /etc/systemd/system/smart-garden-protector.service > /dev/null <<EOF
[Unit]
Description=Smart Garden Protector
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$PROJECT_DIR
Environment=PATH=$PROJECT_DIR/venv/bin
ExecStart=$PROJECT_DIR/venv/bin/python $PROJECT_DIR/main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Reload systemd and enable service
sudo systemctl daemon-reload
sudo systemctl enable smart-garden-protector.service

# Configure firewall
echo "🔥 Configuring firewall..."
sudo ufw allow 8080/tcp
sudo ufw --force enable

# Create configuration file
echo "⚙️  Creating configuration file..."
cat > config.env <<EOF
# Smart Garden Protector Configuration
# Copy this file to .env and modify as needed

# Email Configuration (required for notifications)
EMAIL_USER=your_email@gmail.com
EMAIL_PASSWORD=your_app_password
NOTIFICATION_EMAIL=your_notification_email@gmail.com
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587

# System Configuration
DETECTION_INTERVAL=1.0
MIN_CONFIDENCE_THRESHOLD=0.5
WATER_SPRAYER_ENABLED=true
SPRAY_DURATION=2.0
SPRAY_COOLDOWN=30.0
NOTIFICATIONS_ENABLED=true
EMAIL_ENABLED=true

# Storage Configuration
MAX_STORAGE_DAYS=30
MAX_STORAGE_SIZE_GB=5
IMAGE_COMPRESSION_QUALITY=85

# Web Interface
HOST=0.0.0.0
PORT=8080
DEBUG=false
EOF

# Create startup script
echo "🚀 Creating startup script..."
cat > start.sh <<'EOF'
#!/bin/bash
cd /home/$USER/smart_garden_protector
source venv/bin/activate
python main.py
EOF
chmod +x start.sh

# Create stop script
echo "🛑 Creating stop script..."
cat > stop.sh <<'EOF'
#!/bin/bash
sudo systemctl stop smart-garden-protector
EOF
chmod +x stop.sh

# Create status script
echo "📊 Creating status script..."
cat > status.sh <<'EOF'
#!/bin/bash
sudo systemctl status smart-garden-protector
EOF
chmod +x status.sh

# Create log viewer script
echo "📋 Creating log viewer script..."
cat > logs.sh <<'EOF'
#!/bin/bash
sudo journalctl -u smart-garden-protector -f
EOF
chmod +x logs.sh

# Create backup script
echo "💾 Creating backup script..."
cat > backup.sh <<'EOF'
#!/bin/bash
BACKUP_DIR="/home/$USER/smart_garden_backups"
mkdir -p "$BACKUP_DIR"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
tar -czf "$BACKUP_DIR/smart_garden_protector_$TIMESTAMP.tar.gz" \
    --exclude=venv \
    --exclude=__pycache__ \
    --exclude="*.pyc" \
    .
echo "Backup created: $BACKUP_DIR/smart_garden_protector_$TIMESTAMP.tar.gz"
EOF
chmod +x backup.sh

# Create update script
echo "🔄 Creating update script..."
cat > update.sh <<'EOF'
#!/bin/bash
echo "Updating Smart Garden Protector..."
sudo systemctl stop smart-garden-protector
git pull origin main
source venv/bin/activate
pip install -r requirements.txt
sudo systemctl start smart-garden-protector
echo "Update complete!"
EOF
chmod +x update.sh

# Set up log rotation
echo "📝 Setting up log rotation..."
sudo tee /etc/logrotate.d/smart-garden-protector > /dev/null <<EOF
$PROJECT_DIR/logs/*.log {
    daily
    missingok
    rotate 7
    compress
    delaycompress
    notifempty
    create 644 $USER $USER
    postrotate
        sudo systemctl reload smart-garden-protector
    endscript
}
EOF

# Create cron job for cleanup
echo "🧹 Setting up automatic cleanup..."
(crontab -l 2>/dev/null; echo "0 2 * * * $PROJECT_DIR/cleanup.sh") | crontab -

# Create cleanup script
cat > cleanup.sh <<'EOF'
#!/bin/bash
cd /home/$USER/smart_garden_protector
source venv/bin/activate
python -c "
from storage_manager import StorageManager
from config import Config
config = Config()
storage = StorageManager(config)
storage.cleanup_old_data()
print('Cleanup completed')
"
EOF
chmod +x cleanup.sh

# Final setup instructions
echo ""
echo "✅ Installation completed successfully!"
echo ""
echo "📋 Next steps:"
echo "1. Copy config.env to .env and configure your email settings:"
echo "   cp config.env .env"
echo "   nano .env"
echo ""
echo "2. Configure your email settings in .env file"
echo "   - Set EMAIL_USER to your Gmail address"
echo "   - Set EMAIL_PASSWORD to your Gmail app password"
echo "   - Set NOTIFICATION_EMAIL to where you want notifications sent"
echo ""
echo "3. Start the service:"
echo "   sudo systemctl start smart-garden-protector"
echo ""
echo "4. Check status:"
echo "   sudo systemctl status smart-garden-protector"
echo ""
echo "5. View logs:"
echo "   ./logs.sh"
echo ""
echo "6. Access web interface:"
echo "   http://$(hostname -I | awk '{print $1}'):8080"
echo ""
echo "🔧 Useful commands:"
echo "   ./start.sh    - Start the system"
echo "   ./stop.sh     - Stop the system"
echo "   ./status.sh   - Check system status"
echo "   ./logs.sh     - View live logs"
echo "   ./backup.sh   - Create backup"
echo "   ./update.sh   - Update system"
echo ""
echo "📚 For more information, see README.md"
echo ""
echo "🎉 Smart Garden Protector is ready to protect your garden!"









































