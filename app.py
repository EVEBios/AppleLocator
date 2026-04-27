import math
import random
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import messagebox, ttk

import tkintermapview

PMD3_CMD = [sys.executable, "-m", "pymobiledevice3"]


def _random_offset(
    lat: float, lon: float, radius_m: float
) -> tuple[float, float]:
    r = radius_m * math.sqrt(random.random())
    theta = random.uniform(0.0, 2.0 * math.pi)
    dx = r * math.cos(theta)
    dy = r * math.sin(theta)
    d_lat = dy / 111320.0
    d_lon = dx / (111320.0 * math.cos(math.radians(lat)))
    return lat + d_lat, lon + d_lon


class LocatorApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("AppleLocator")
        self.root.geometry("1100x760")

        self.marker: tkintermapview.CanvasPositionMarker | None = None
        self.auto_push = tk.BooleanVar(value=True)

        self._build_ui()

    def _build_ui(self) -> None:
        toolbar = ttk.Frame(self.root)
        toolbar.pack(side=tk.TOP, fill=tk.X, padx=8, pady=6)

        ttk.Label(toolbar, text="搜索地名/坐标:").pack(side=tk.LEFT)
        self.search_entry = ttk.Entry(toolbar, width=42)
        self.search_entry.pack(side=tk.LEFT, padx=4)
        self.search_entry.bind("<Return>", self._on_search)
        ttk.Button(toolbar, text="跳转", command=self._on_search).pack(side=tk.LEFT)

        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(
            side=tk.LEFT, fill=tk.Y, padx=10
        )

        ttk.Checkbutton(
            toolbar, text="点击地图自动推送", variable=self.auto_push
        ).pack(side=tk.LEFT)
        ttk.Button(toolbar, text="推送当前点", command=self._push_marker).pack(
            side=tk.LEFT, padx=4
        )
        ttk.Button(toolbar, text="清除模拟定位", command=self._clear_location).pack(
            side=tk.LEFT
        )

        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(
            side=tk.LEFT, fill=tk.Y, padx=10
        )
        ttk.Button(
            toolbar,
            text="无锡 (31.589980, 120.401660) ±100m",
            command=lambda: self._goto_and_push(
                *_random_offset(31.589980, 120.401660, 100.0)
            ),
        ).pack(side=tk.LEFT)

        self.status_var = tk.StringVar(
            value="就绪。请先在另一终端执行: sudo python3 -m pymobiledevice3 remote tunneld"
        )
        status = ttk.Label(self.root, textvariable=self.status_var, anchor=tk.W)
        status.pack(side=tk.BOTTOM, fill=tk.X, padx=8, pady=4)

        self.map = tkintermapview.TkinterMapView(self.root, corner_radius=0)
        self.map.pack(fill=tk.BOTH, expand=True)
        self.map.set_position(39.9042, 116.4074)
        self.map.set_zoom(12)
        self.map.add_left_click_map_command(self._on_map_click)

    def _on_map_click(self, coords: tuple[float, float]) -> None:
        lat, lon = coords
        if self.marker is not None:
            self.marker.delete()
        self.marker = self.map.set_marker(
            lat, lon, text=f"{lat:.6f}, {lon:.6f}"
        )
        if self.auto_push.get():
            self._push(lat, lon)

    def _goto_and_push(self, lat: float, lon: float) -> None:
        self.map.set_position(lat, lon)
        self.map.set_zoom(15)
        if self.marker is not None:
            self.marker.delete()
        self.marker = self.map.set_marker(
            lat, lon, text=f"{lat:.6f}, {lon:.6f}"
        )
        self._push(lat, lon)

    def _push_marker(self) -> None:
        if self.marker is None:
            messagebox.showinfo("提示", "请先在地图上点选一个点")
            return
        lat, lon = self.marker.position
        self._push(lat, lon)

    def _push(self, lat: float, lon: float) -> None:
        self._set_status(f"推送中: {lat:.6f}, {lon:.6f} ...")
        threading.Thread(
            target=self._do_push, args=(lat, lon), daemon=True
        ).start()

    def _do_push(self, lat: float, lon: float) -> None:
        try:
            result = subprocess.run(
                PMD3_CMD + [
                    "developer", "dvt", "simulate-location",
                    "set", "--", str(lat), str(lon),
                ],
                capture_output=True, text=True, timeout=20,
            )
        except FileNotFoundError:
            self._popup_error(
                "缺少 pymobiledevice3",
                "未安装 pymobiledevice3，请运行:\n  python3 -m pip install -U pymobiledevice3",
            )
            return
        except subprocess.TimeoutExpired:
            self._set_status("推送超时，请检查 tunneld 是否运行、设备是否解锁信任")
            return

        if result.returncode == 0:
            self._set_status(f"已推送: {lat:.6f}, {lon:.6f}")
        else:
            err = (result.stderr or result.stdout).strip()
            self._set_status(f"失败: {err.splitlines()[-1][:200] if err else '未知错误'}")
            self._popup_error("推送失败", err or "无错误输出")

    def _clear_location(self) -> None:
        self._set_status("清除中...")

        def task() -> None:
            try:
                result = subprocess.run(
                    PMD3_CMD + ["developer", "dvt", "simulate-location", "clear"],
                    capture_output=True, text=True, timeout=20,
                )
            except FileNotFoundError:
                self._popup_error(
                    "缺少 pymobiledevice3",
                    "请安装: python3 -m pip install -U pymobiledevice3",
                )
                return
            except subprocess.TimeoutExpired:
                self._set_status("清除超时，请检查 tunneld 与设备连接")
                return

            if result.returncode == 0:
                self._set_status("已清除模拟定位")
            else:
                err = (result.stderr or result.stdout).strip()
                self._set_status(f"清除失败: {err.splitlines()[-1][:200] if err else ''}")

        threading.Thread(target=task, daemon=True).start()

    def _on_search(self, _event: object = None) -> None:
        query = self.search_entry.get().strip()
        if not query:
            return
        try:
            lat_str, lon_str = (s.strip() for s in query.split(","))
            lat, lon = float(lat_str), float(lon_str)
            self.map.set_position(lat, lon)
            self.map.set_zoom(15)
            self._on_map_click((lat, lon))
            return
        except ValueError:
            pass

        try:
            self.map.set_address(query, marker=False)
            self._set_status(f"已跳转: {query}")
        except Exception as e:
            messagebox.showerror("搜索失败", str(e))

    def _set_status(self, text: str) -> None:
        self.root.after(0, lambda: self.status_var.set(text))

    def _popup_error(self, title: str, msg: str) -> None:
        self.root.after(0, lambda: messagebox.showerror(title, msg))


def main() -> None:
    root = tk.Tk()
    LocatorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
