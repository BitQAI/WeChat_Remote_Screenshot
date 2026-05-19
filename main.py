import io
import win32gui
import win32ui
import win32con
import ctypes
import time
from ctypes import wintypes
from PIL import Image
from fastapi import FastAPI, Response, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

# 开启 DPI 感知
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    ctypes.windll.user32.SetProcessDPIAware()

app = FastAPI()

# 安全配置：建议设置一个复杂的 Token
API_TOKEN = "your_secret_token_here"

# 允许跨域
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_window_handle(title_part):
    """查找包含 title_part 的窗口句柄"""
    hwnd = None
    def callback(handle, _):
        nonlocal hwnd
        try:
            # 获取窗口标题时可能遇到权限或句柄失效问题
            title = win32gui.GetWindowText(handle)
            if title_part.lower() in title.lower():
                if win32gui.IsWindowVisible(handle):
                    hwnd = handle
                    return False # 找到后停止枚举
        except Exception:
            pass
        return True
    
    try:
        win32gui.EnumWindows(callback, None)
    except Exception as e:
        # 捕获 EnumWindows 可能抛出的异常，例如 (258, 'EnumWindows', '等待的操作过时')
        # 这通常是因为某个回调返回 False 停止枚举时产生的特殊系统错误码
        if hwnd:
            return hwnd
        print(f"EnumWindows error: {e}")
    return hwnd

def handle_relogin():
    """检测并处理‘重新登录’弹窗"""
    # 查找所有标题为“微信”的可见窗口
    hwnds = []
    def callback(h, _):
        if win32gui.IsWindowVisible(h) and win32gui.GetWindowText(h) == "微信":
            hwnds.append(h)
        return True
    win32gui.EnumWindows(callback, None)

    for h in hwnds:
        l, t, r, b = win32gui.GetWindowRect(h)
        w, ht = r - l, b - t
        # 弹窗检测逻辑：微信主窗口很大，弹窗通常很小（约 300x200 到 450x350）
        if 200 < w < 500 and 150 < ht < 400:
            print(f"检测到可能的‘重新登录’弹窗 (尺寸: {w}x{ht})，尝试自动处理...")
            # 1. 发送回车键点击弹窗的“确定”
            win32gui.PostMessage(h, win32con.WM_KEYDOWN, win32con.VK_RETURN, 0)
            win32gui.PostMessage(h, win32con.WM_KEYUP, win32con.VK_RETURN, 0)
            time.sleep(2)
            
            # 2. 查找主窗口并尝试点击“登录”按钮
            # 登录界面的主窗口通常会切换回特定的待登录状态，发送回车通常能触发登录按钮
            main_hwnd = get_window_handle("微信")
            if main_hwnd:
                print("尝试触发主界面登录按钮...")
                win32gui.PostMessage(main_hwnd, win32con.WM_KEYDOWN, win32con.VK_RETURN, 0)
                win32gui.PostMessage(main_hwnd, win32con.WM_KEYUP, win32con.VK_RETURN, 0)
                print("等待二维码加载 (5秒)...")
                time.sleep(5) 
            return True
    return False

def capture_window(hwnd):
    """截取窗口内容"""
    # 强制窗口从最小化恢复并置顶，否则截图可能是黑屏或旧缓存
    if win32gui.IsIconic(hwnd):
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
    
    # 获取实际窗口矩形 (考虑 DPI 和 DWM 边框)
    rect = wintypes.RECT()
    DWMWA_EXTENDED_FRAME_BOUNDS = 9
    ctypes.windll.dwmapi.DwmGetWindowAttribute(
        wintypes.HWND(hwnd),
        wintypes.DWORD(DWMWA_EXTENDED_FRAME_BOUNDS),
        ctypes.byref(rect),
        ctypes.sizeof(rect)
    )
    
    width = rect.right - rect.left
    height = rect.bottom - rect.top

    if width <= 0 or height <= 0:
        return None

    # 获取窗口 DC
    hwnd_dc = win32gui.GetWindowDC(hwnd)
    mfc_dc = win32ui.CreateDCFromHandle(hwnd_dc)
    save_dc = mfc_dc.CreateCompatibleDC()

    # 创建位图对象
    bitmap = win32ui.CreateBitmap()
    bitmap.CreateCompatibleBitmap(mfc_dc, width, height)
    save_dc.SelectObject(bitmap)

    # 优先尝试 PrintWindow (对部分后台窗口有效，支持圆角和阴影处理)
    # PW_RENDERFULLCONTENT = 0x00000002 (Win8.1+)
    result = ctypes.windll.user32.PrintWindow(hwnd, save_dc.GetSafeHdc(), 2)
    
    if not result:
        # 如果 PrintWindow 失败，回退到 BitBlt
        save_dc.BitBlt((0, 0), (width, height), mfc_dc, (0, 0), win32con.SRCCOPY)
    
    # 转换为 PIL Image
    bmp_info = bitmap.GetInfo()
    bmp_str = bitmap.GetBitmapBits(True)
    img = Image.frombuffer('RGB', (bmp_info['bmWidth'], bmp_info['bmHeight']), bmp_str, 'raw', 'BGRX', 0, 1)

    # 清理资源
    win32gui.DeleteObject(bitmap.GetHandle())
    save_dc.DeleteDC()
    mfc_dc.DeleteDC()
    win32gui.ReleaseDC(hwnd, hwnd_dc)

    return img

@app.get("/screenshot")
async def screenshot(title: str = "微信", token: str = None):
    if token != API_TOKEN:
        raise HTTPException(status_code=403, detail="Invalid API Token")
    
    # 截图前先检查是否有重新登录弹窗
    handle_relogin()
    
    hwnd = get_window_handle(title)
    if not hwnd:
        raise HTTPException(status_code=404, detail="WeChat window not found")
    
    img = capture_window(hwnd)
    if not img:
        raise HTTPException(status_code=500, detail="Failed to capture window")
    
    # 将图片保存到字节流
    img_byte_arr = io.BytesIO()
    img.save(img_byte_arr, format='PNG')
    img_byte_arr = img_byte_arr.getvalue()
    
    return Response(content=img_byte_arr, media_type="image/png")

if __name__ == "__main__":
    # 监听 0.0.0.0 以支持非本地访问
    uvicorn.run(app, host="0.0.0.0", port=8000)
