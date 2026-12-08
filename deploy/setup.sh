#!/usr/bin/env bash
# 数途 · 一键部署脚本（Ubuntu 20.04/22.04/24.04 · Debian 11/12）
# 用法：在服务器上以 root 执行
#   curl -fsSL https://raw.githubusercontent.com/shiyujie0106-hub/syj/main/deploy/setup.sh | bash
# 或者先把仓库拉下来再执行：
#   bash deploy/setup.sh
#
# 可用环境变量覆盖：
#   REPO=...   仓库地址（默认走 GitHub；国内慢可换成你的镜像）
#   PORT=8501  Streamlit 监听端口（只监听 127.0.0.1，由 nginx 转发）
#   DOMAIN=... 有域名就填，脚本会自动把 nginx server_name 换成它

set -euo pipefail

REPO="${REPO:-https://github.com/shiyujie0106-hub/syj.git}"
APP_DIR="${APP_DIR:-/opt/shutu}"
APP_USER="${APP_USER:-shutu}"
PORT="${PORT:-8501}"
DOMAIN="${DOMAIN:-_}"
PIP_MIRROR="${PIP_MIRROR:-https://pypi.tuna.tsinghua.edu.cn/simple}"

say() { printf '\n\033[1;34m==> %s\033[0m\n' "$*"; }

if [[ $EUID -ne 0 ]]; then
  echo "请用 root 运行：sudo bash $0" >&2
  exit 1
fi

say "1/6 安装系统依赖"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq python3 python3-venv python3-pip git nginx curl

say "2/6 创建运行用户 ${APP_USER}"
if ! id -u "$APP_USER" >/dev/null 2>&1; then
  useradd -r -m -d "/home/${APP_USER}" -s /bin/bash "$APP_USER"
fi

say "3/6 拉取代码到 ${APP_DIR}"
if [[ -d "${APP_DIR}/.git" ]]; then
  git -C "$APP_DIR" fetch --all -q && git -C "$APP_DIR" reset --hard -q origin/main
else
  mkdir -p "$APP_DIR"
  git clone -q "$REPO" "$APP_DIR"
fi

say "4/6 建虚拟环境并装依赖（走清华镜像）"
python3 -m venv "${APP_DIR}/.venv"
"${APP_DIR}/.venv/bin/pip" install -q -U pip -i "$PIP_MIRROR"
"${APP_DIR}/.venv/bin/pip" install -q -r "${APP_DIR}/requirements.txt" -i "$PIP_MIRROR"

say "5/6 配置 systemd 服务"
cat > /etc/systemd/system/shutu.service <<EOF
[Unit]
Description=Shutu - Math Curriculum Diagnosis Platform
After=network.target

[Service]
Type=simple
User=${APP_USER}
WorkingDirectory=${APP_DIR}
Environment="PATH=${APP_DIR}/.venv/bin"
ExecStart=${APP_DIR}/.venv/bin/streamlit run app.py \\
    --server.port ${PORT} \\
    --server.address 127.0.0.1 \\
    --server.headless true \\
    --server.enableCORS false \\
    --server.enableXsrfProtection true \\
    --browser.gatherUsageStats false
Restart=always
RestartSec=3
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

chown -R "${APP_USER}:${APP_USER}" "$APP_DIR"
systemctl daemon-reload
systemctl enable --now shutu >/dev/null
systemctl restart shutu

say "6/6 配置 nginx 反向代理"
cat > /etc/nginx/sites-available/shutu <<EOF
server {
    listen 80;
    server_name ${DOMAIN};

    client_max_body_size 30m;

    location / {
        proxy_pass http://127.0.0.1:${PORT};
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;

        # Streamlit 用 WebSocket，超时要放宽
        proxy_read_timeout 86400;
        proxy_send_timeout 86400;
        proxy_buffering off;
    }
}
EOF
ln -sf /etc/nginx/sites-available/shutu /etc/nginx/sites-enabled/shutu
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl reload nginx

sleep 3
say "部署完成，健康检查："
if curl -fs "http://127.0.0.1:${PORT}/_stcore/health" >/dev/null; then
  echo "  ✔ Streamlit 已启动"
else
  echo "  ✘ 后端未就绪，查看日志：journalctl -u shutu -n 50 --no-pager"
fi

IP=$(curl -s --max-time 5 https://api.ipify.org || echo "你的服务器IP")
cat <<EOF

访问地址：
  http://${IP}/                 （本机/内网）
  http://${DOMAIN}/             （已绑定域名时）

常用命令：
  systemctl status shutu        查看状态
  systemctl restart shutu       重启
  journalctl -u shutu -f        看实时日志
  cd ${APP_DIR} && git pull && systemctl restart shutu    更新代码

下一步（建议）：
  1) 云厂商控制台「安全组」放行 80/443（以及 8501，如果直连）
  2) 有域名的话：apt install -y certbot python3-certbot-nginx && certbot --nginx -d 你的域名
EOF
