#!/bin/bash
# ELK Stack Installation Script for Ubuntu 22.04
# Run as root: sudo bash setup_elk.sh

set -e

echo "============================================"
echo "  ELK Stack Installation for SSH AI Project"
echo "============================================"

# 1. Prerequisites
echo "[1/6] Installing prerequisites..."
apt-get update
apt-get install -y apt-transport-https openjdk-17-jdk wget curl gnupg2

# 2. Add Elastic repository
echo "[2/6] Adding Elastic repository..."
wget -qO - https://artifacts.elastic.co/GPG-KEY-elasticsearch | gpg --dearmor -o /usr/share/keyrings/elastic-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/elastic-keyring.gpg] https://artifacts.elastic.co/packages/8.x/apt stable main" | tee /etc/apt/sources.list.d/elastic-8.x.list
apt-get update

# 3. Install Elasticsearch
echo "[3/6] Installing Elasticsearch..."
apt-get install -y elasticsearch
cat > /etc/elasticsearch/elasticsearch.yml << 'ESCONF'
cluster.name: ssh-ai-cluster
node.name: node-1
path.data: /var/lib/elasticsearch
path.logs: /var/log/elasticsearch
network.host: 0.0.0.0
http.port: 9200
discovery.type: single-node
xpack.security.enabled: false
xpack.security.http.ssl.enabled: false
ESCONF
systemctl daemon-reload
systemctl enable elasticsearch
systemctl start elasticsearch

# 4. Install Logstash
echo "[4/6] Installing Logstash..."
apt-get install -y logstash
cp /opt/capstone-project/config/logstash/ssh-logs.conf /etc/logstash/conf.d/
systemctl enable logstash
systemctl start logstash

# 5. Install Kibana
echo "[5/6] Installing Kibana..."
apt-get install -y kibana
cat > /etc/kibana/kibana.yml << 'KBCONF'
server.port: 5601
server.host: "0.0.0.0"
server.name: "ssh-ai-kibana"
elasticsearch.hosts: ["http://localhost:9200"]
KBCONF
systemctl enable kibana
systemctl start kibana

# 6. Verify installation
echo "[6/6] Verifying installation..."
sleep 10
echo "Elasticsearch status:"
curl -s http://localhost:9200/_cluster/health?pretty || echo "Elasticsearch not ready yet"
echo ""
echo "Kibana should be available at http://<server-ip>:5601"

# Apply index template
echo "Applying SSH logs index template..."
curl -s -X PUT "http://localhost:9200/_index_template/ssh-logs-template" \
  -H 'Content-Type: application/json' \
  -d @/opt/capstone-project/config/elasticsearch/ssh-index-template.json || echo "Template will be applied when data arrives"

echo ""
echo "============================================"
echo "  ELK Stack Installation Complete!"
echo "============================================"
echo "  Elasticsearch: http://localhost:9200"
echo "  Kibana:        http://localhost:5601"
echo "============================================"
