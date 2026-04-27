# AppleLocator Windows 部署指南

适用 Windows 10 / 11，iPhone iOS 17 及以上。

---

## 一、前置安装（一次性）

### 1. Python 3.10+
- 去 <https://www.python.org/downloads/windows/> 下载 **Python 3.12** 安装包。
- 安装时**务必勾选** `Add python.exe to PATH`。
- 安装完成后，在 PowerShell 验证：
  ```powershell
  python --version
  ```

### 2. Apple Mobile Device Support（USB 通信驱动）
两选一：
- **方式 A**：装完整版 iTunes（最省事）<https://www.apple.com/itunes/>
- **方式 B**：只装驱动 —— 下载 iTunes 安装包后用 7-Zip 解压，里面找到 `AppleMobileDeviceSupport64.msi` 单独运行。

装完插上 iPhone，设备管理器里应能看到 *Apple Mobile Device USB Driver*。

### 3. WinTUN 驱动（iOS 17+ 隧道必须）
- 到 <https://www.wintun.net/> 下载 `wintun-x.x.x.zip`。
- 解压后把 `bin\amd64\wintun.dll` 复制到 `C:\Windows\System32\`。
- 64 位系统选 `amd64`，ARM64 设备选 `arm64`。

### 4. iPhone 端设置
1. 数据线连接电脑，第一次连接弹"信任此电脑" → **信任**。
2. iPhone：**设置 → 隐私与安全性 → 开发者模式 → 打开 → 重启设备**。
3. 重启后再次解锁，确认开发者模式已激活。

---

## 二、项目部署

打开 PowerShell（普通权限即可），切到项目目录：

```powershell
cd C:\path\to\AppleLocator
```

### 1. 创建虚拟环境并安装依赖
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -U pip
pip install -r requirements.txt
```

> 如果 `Activate.ps1` 报"禁止运行脚本"，先执行一次：
> ```powershell
> Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
> ```

---

## 三、日常使用流程

### 终端 A：启动隧道（**必须以管理员身份**运行 PowerShell）

```powershell
cd C:\path\to\AppleLocator
.\.venv\Scripts\python.exe -m pymobiledevice3 remote tunneld
```

成功后会持续打印日志，**不要关这个窗口**。看到类似：
```
INFO: Started server process
INFO: Uvicorn running on http://127.0.0.1:49151
```
即正常。

### 终端 B：启动 App（普通权限即可）

```powershell
cd C:\path\to\AppleLocator
.\.venv\Scripts\Activate.ps1
python app.py
```

界面出现后：
- 直接点地图 → 自动推送到 iPhone
- 顶部搜索框输入地名或 `纬度,经度` 跳转
- "无锡 ±100m" 按钮：以预设点为圆心 100m 内随机推送
- "清除模拟定位"：恢复 iPhone 真实 GPS

---

## 四、常见问题

| 现象 | 原因 / 处理 |
|---|---|
| `Failed to load wintun.dll` | WinTUN 没装或位数错，按上面"前置 3"重装 |
| `No device found` | iTunes 驱动没装；或 USB 线只能充电；或 iPhone 没解锁 |
| `Developer mode is not enabled` | iPhone 端开发者模式未开 / 未重启 |
| 隧道终端没权限 / 一闪退 | PowerShell 没有以管理员身份打开 |
| App 窗口空白 | 装的是 Microsoft Store 版 Python，换 python.org 版本重装 |
| `pip` 报 SSL 错误 | 升级 pip：`python -m pip install -U pip` |
| 推送后 iPhone 位置没变 | 杀掉地图 App 重开；或检查 tunneld 终端是否报错 |

---

## 五、更新依赖
```powershell
.\.venv\Scripts\Activate.ps1
pip install -U pymobiledevice3 tkintermapview Pillow
```

---

## 六、卸载
- 删除项目文件夹即可。
- WinTUN：删除 `C:\Windows\System32\wintun.dll`。
- AMDS：控制面板 → 卸载 *Apple Mobile Device Support*。
