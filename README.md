# 微信窗口远程截图工具 (MVP)

## 1. 依赖安装
请确保已安装 Python 3.x，在项目目录下运行：
```bash
pip install -r requirements.txt
```

## 2. 运行方式
启动后台服务：
```bash
python main.py
```
默认会在 `http://127.0.0.1:8000` 启动。

## 3. API 使用示例

### 截图接口
默认截取窗口名称包含“微信”的窗口（需携带 token）：
`GET http://127.0.0.1:8000/screenshot?token=your_secret_token_here`

指定窗口标题：
`GET http://127.0.0.1:8000/screenshot?title=WeChat&token=your_secret_token_here`

## 5. 公网访问部署（内网穿透）
如果 A 电脑和 B 电脑不在同一局域网，需要将 A 电脑的服务暴露到公网。推荐使用 **cpolar** 或 **ngrok**。

### 方案 A：使用 VS Code Dev Tunnels (推荐)
1.  在 VS Code 中打开 **“端口 (Ports)”** 面板。
2.  点击 **“转发端口 (Forward a Port)”**，输入 `8000`。
3.  在“端口访问”列，右键选择 **“公共 (Public)”**。
4.  复制 **“转发地址”**。
5.  **B 电脑访问**：`https://你的转发地址.devtunnels.ms/screenshot?token=your_secret_token_here`

### 方案 B：使用 cpolar

### 方案 B：路由器端口转发 (需要公网 IP)
1.  **A 电脑设置固定 IP**：在路由器设置中为 A 电脑分配固定局域网 IP。
2.  **设置端口转发**：在路由器后台将公网 `8000` 端口映射到 A 电脑的 `8000` 端口。
3.  **DDNS**：如果你的公网 IP 会变，建议配置 DDNS。

## 6. 安全警示
- **务必修改 `main.py` 中的 `API_TOKEN`**！
- 公网暴露服务具有风险，请确保 Token 足够复杂。
