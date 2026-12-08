# 部署到自己的轻量服务器

目标：把 `https://mrf8zwdd7naidkw272sdfp.streamlit.app/` 搬到你自己的服务器上，
访问更快、不怕休眠、SQLite 数据真正存得住。

---

## 一、买什么配置

| 项 | 建议 |
|---|---|
| 配置 | **1 核 2G** 足够（这个应用内存占用约 300–500MB） |
| 系统 | Ubuntu 22.04 / 24.04 LTS（脚本按 Debian 系写的） |
| 带宽 | 3–5 Mbps 够，多人同时看图表建议 5 Mbps |
| 地域 | 主要给国内老师看 → 选国内；只是自己演示 → 香港/境外免备案 |
| 系统盘 | 40G 够（装完约 1.5G） |

> ⚠️ **备案问题**：国内服务器用**域名 + 80/443** 必须备案。没备案就用 `IP:8501` 直连，
> 或者买香港/新加坡的机器（免备案，但国内访问稍慢）。

---

## 二、最快路径：一条命令

SSH 登录服务器（root），执行：

```bash
curl -fsSL https://raw.githubusercontent.com/shiyujie0106-hub/syj/main/deploy/setup.sh | bash
```

脚本会依次做：装 python/nginx/git → 建 `shutu` 用户 → 拉代码到 `/opt/shutu` →
建虚拟环境装依赖（走清华镜像）→ 配 systemd 开机自启 → 配 nginx 反代（含 WebSocket）→ 健康检查。

跑完会打印访问地址。**如果国内拉 GitHub 慢**，先把仓库 clone 到别处再传上去：

```bash
# 本地打包（在 Windows 上）
# 把 D:\dsh\shutu-app 打成 zip，用 scp 传上去，再在服务器解压执行 bash deploy/setup.sh
```

带域名的写法：

```bash
DOMAIN=shutu.example.com bash deploy/setup.sh
```

---

## 三、如果不想用脚本，手动三步

```bash
# 1. 装环境
apt update && apt install -y python3 python3-venv python3-pip git nginx

# 2. 放代码 + 装依赖
mkdir -p /opt/shutu && cd /opt/shutu
git clone https://github.com/shiyujie0106-hub/syj.git .
python3 -m venv .venv
.venv/bin/pip install -U pip -i https://pypi.tuna.tsinghua.edu.cn/simple
.venv/bin/pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 3. 试跑（前台，Ctrl+C 退出）
.venv/bin/streamlit run app.py --server.port 8501 --server.address 0.0.0.0
```

浏览器打开 `http://服务器IP:8501` 能看到页面，就说明前端没问题；
然后再按脚本里的方式配 systemd + nginx（见 `deploy/setup.sh` 第 5、6 步）。

---

## 四、必须做的一步：放行端口

云厂商的**安全组**默认只开 22。到控制台 → 轻量应用服务器 → 防火墙/安全组，加规则：

| 端口 | 协议 | 用途 |
|---|---|---|
| 80 | TCP | HTTP（用 nginx 时） |
| 443 | TCP | HTTPS |
| 8501 | TCP | 直连 Streamlit（不用 nginx 时） |

服务器本机防火墙（如果开了 ufw）：

```bash
ufw allow 80,443/tcp
```

---

## 五、为什么比 Streamlit Cloud 好

| | Streamlit Cloud 免费版 | 自己的服务器 |
|---|---|---|
| 休眠 | 闲置会睡，首位访客等 20–60s | 常驻，随时秒开 |
| 数据 | 重启清空 | **SQLite 落在 /opt/shutu/shutu.db，永久保存** |
| 网络 | 国内访问不稳，需要代理分流 | 直连 |
| 内存 | 1G 上限 | 看你买多大 |
| 成本 | 免费 | 约 ¥60–100/月 |

部署后，「新建学校 / 编辑课程 / 导入 Excel」全部真持久化——这是之前云端一直做不到的。

---

## 六、更新代码

```bash
cd /opt/shutu
git pull
.venv/bin/pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
systemctl restart shutu
```

---

## 七、常见问题

**Q：打开是 502 Bad Gateway**
后端没起来。`journalctl -u shutu -n 50 --no-pager` 看报错，多半是依赖没装全或 Python 版本太低。

**Q：页面能开但一直转圈 / 图表不出来**
nginx 没配 WebSocket。检查 `proxy_set_header Upgrade $http_upgrade;` 和
`proxy_set_header Connection "upgrade";` 这两行是否存在。

**Q：改完代码页面没变**
Streamlit 有缓存，`systemctl restart shutu` 之后浏览器 **Ctrl+F5** 强刷。

**Q：想换端口**
改 `/etc/systemd/system/shutu.service` 里的 `--server.port`，同步改 nginx 的 `proxy_pass`，
然后 `systemctl daemon-reload && systemctl restart shutu && systemctl reload nginx`。

**Q：数据库文件在哪**
`/opt/shutu/shutu.db`。备份就是 `cp shutu.db shutu.db.bak.$(date +%F)`。
