import tkinter as tk
from tkinter import ttk
import psutil
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from matplotlib.animation import FuncAnimation
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import datetime
import platform
import os

# ------------------ Widgets ------------------ #
def uptime_info(parent):
    label = tk.Label(parent, font=("Arial", 12), justify="center", padx=10, pady=10)
    label.pack(expand=True)

    def update_uptime():
        boot_time = datetime.datetime.fromtimestamp(psutil.boot_time())
        now = datetime.datetime.now()
        uptime = now - boot_time
        uptime_str = str(uptime).split('.')[0]  # hh:mm:ss

        label.config(text=f"System Uptime:\n{uptime_str}")
        parent.after(1000, update_uptime)  # Update every second

    update_uptime()


def cpu_graph(parent, window_size=10):
    x_data, y_data = [], []

    fig, ax = plt.subplots()
    line, = ax.plot([], [], marker='o')
    ax.set_title("CPU Usage Over Time")
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("CPU Usage (%)")
    ax.set_ylim(0, 100)
    ax.grid(True)

    canvas = FigureCanvasTkAgg(fig, master=parent)
    canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def update(frame):
        cpu = psutil.cpu_percent(interval=None)
        x_data.append(frame)
        y_data.append(cpu)

        if len(x_data) > window_size:
            x_data.pop(0)
            y_data.pop(0)

        line.set_data(x_data, y_data)
        # keep a valid x range even at start
        x0 = x_data[0] if x_data else 0
        x1 = x_data[-1] if x_data else window_size
        if x0 == x1:
            x1 += 1
        ax.set_xlim(x0, x1)
        canvas.draw_idle()
        return line,

    ani = animation.FuncAnimation(fig, update, interval=1000, cache_frame_data=False)
    return ani


def disk_graph(parent, drive_path='C:\\'):
    try:
        usage = psutil.disk_usage(drive_path)
        labels = ['Used', 'Free']
        sizes = [usage.used, usage.free]
        colors = ['#ff9999', '#99ff99']  # optional

        fig, ax = plt.subplots()
        ax.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%', startangle=140)
        ax.set_title(f"Disk Usage for {drive_path}")
        ax.axis('equal')

        canvas = FigureCanvasTkAgg(fig, master=parent)
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        canvas.draw_idle()
    except Exception as e:
        tk.Label(parent, text=f"Error accessing {drive_path}: {e}", fg="red").pack(padx=6, pady=6)


def network_graph(parent, window_size=10):
    x_data, up_data, down_data = [], [], []

    net_io = psutil.net_io_counters()
    prev_sent = net_io.bytes_sent
    prev_recv = net_io.bytes_recv

    fig, ax = plt.subplots()
    up_line, = ax.plot([], [], label='Upload (KB/s)')
    down_line, = ax.plot([], [], label='Download (KB/s)')
    ax.set_title("Network Usage Over Time")
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Speed (KB/s)")
    ax.grid(True)
    ax.legend()

    canvas = FigureCanvasTkAgg(fig, master=parent)
    canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def update(frame):
        nonlocal prev_sent, prev_recv
        net = psutil.net_io_counters()
        curr_sent, curr_recv = net.bytes_sent, net.bytes_recv

        up = max(0.0, (curr_sent - prev_sent) / 1024.0)
        down = max(0.0, (curr_recv - prev_recv) / 1024.0)
        prev_sent, prev_recv = curr_sent, curr_recv

        x_data.append(frame)
        up_data.append(up)
        down_data.append(down)
        if len(x_data) > window_size:
            x_data.pop(0); up_data.pop(0); down_data.pop(0)

        up_line.set_data(x_data, up_data)
        down_line.set_data(x_data, down_data)

        # x limits
        x0 = x_data[0] if x_data else 0
        x1 = x_data[-1] if x_data else window_size
        if x0 == x1: x1 += 1
        ax.set_xlim(x0, x1)

        # y auto-scale with a little headroom
        ymax = max(5.0, max(up_data + down_data) * 1.2 if (up_data or down_data) else 5.0)
        ax.set_ylim(0, ymax)

        canvas.draw_idle()
        return up_line, down_line

    ani = animation.FuncAnimation(fig, update, interval=1000, cache_frame_data=False)
    return ani

def battery_donut_chart(parent):
    # Layout: chart expands (row 0), labels keep space (row 1)
    parent.grid_rowconfigure(0, weight=1)
    parent.grid_rowconfigure(1, weight=0)
    parent.grid_columnconfigure(0, weight=1)

    # Matplotlib canvas
    fig, ax = plt.subplots()
    canvas = FigureCanvasTkAgg(fig, master=parent)
    canvas_widget = canvas.get_tk_widget()
    canvas_widget.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)

    # Labels row
    info = tk.Frame(parent)
    info.grid(row=1, column=0, sticky="ew", padx=6, pady=(0, 8))
    info.grid_columnconfigure(0, weight=1)
    info.grid_columnconfigure(1, weight=1)

    status_label = tk.Label(info, text="", font=("Arial", 12, "bold"), anchor="w")
    time_label   = tk.Label(info, text="", font=("Consolas", 11), anchor="e")
    status_label.grid(row=0, column=0, sticky="w")
    time_label.grid(row=0, column=1, sticky="e")

    # Helper to format seconds nicely
    def _fmt_secs(secs):
        try:
            if secs in (psutil.POWER_TIME_UNLIMITED, psutil.POWER_TIME_UNKNOWN):
                return None
        except Exception:
            pass
        if secs is None or secs < 0:
            return None
        h = secs // 3600
        m = (secs % 3600) // 60
        return f"{h}h {m:02d}m"

    def update(_frame):
        ax.clear()
        try:
            battery = psutil.sensors_battery()
        except Exception:
            battery = None

        if battery is None:
            ax.text(0.5, 0.5, "Battery info not available",
                    ha='center', va='center', fontsize=12)
            ax.set_axis_off()
            status_label.config(text="Battery info not available")
            time_label.config(text="")
            canvas.draw_idle()
            return

        percent  = battery.percent
        charging = battery.power_plugged
        secsleft = getattr(battery, "secsleft", None)

        color = '#4CAF50' if charging else '#66b3ff'
        ax.pie([percent, 100 - percent],
               colors=[color, '#dddddd'],
               startangle=90,
               autopct='%1.1f%%',
               wedgeprops={'width': 0.4})
        ax.set_title("Battery", fontsize=12)
        ax.axis('equal')

        status_label.config(text=f"{percent:.1f}%  ({'Charging' if charging else 'Discharging'})")
        nice_time = _fmt_secs(secsleft)
        time_label.config(
            text=("Time to full: " if charging else "Time remaining: ")
                 + (nice_time if nice_time else "Estimating…")
        )

        canvas.draw_idle()

    ani = FuncAnimation(fig, update, interval=5000, cache_frame_data=False)
    return ani





# -------- NEW: RAM panel (progress bar + mini history graph) -------- #
def ram_panel(parent):
    # Use grid inside this frame so the canvas doesn't cover the labels
    parent.grid_rowconfigure(0, weight=1)   # chart expands
    parent.grid_rowconfigure(1, weight=0)   # labels keep their space
    parent.grid_columnconfigure(0, weight=1)

    # Matplotlib canvas (row 0)
    fig, ax = plt.subplots()
    canvas = FigureCanvasTkAgg(fig, master=parent)
    canvas_widget = canvas.get_tk_widget()
    canvas_widget.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)

    # Label area (row 1)
    info_frame = tk.Frame(parent)
    info_frame.grid(row=1, column=0, sticky="ew", padx=6, pady=(0, 8))
    info_frame.grid_columnconfigure(0, weight=1)
    info_frame.grid_columnconfigure(1, weight=1)

    status_label  = tk.Label(info_frame, text="", font=("Arial", 12, "bold"), anchor="w")
    details_label = tk.Label(info_frame, text="", font=("Consolas", 11), anchor="e")
    status_label.grid(row=0, column=0, sticky="w")
    details_label.grid(row=0, column=1, sticky="e")

    def update(_frame):
        ax.clear()
        mem = psutil.virtual_memory()
        percent  = mem.percent
        used_gb  = mem.used  / (1024 ** 3)
        total_gb = mem.total / (1024 ** 3)

        # dynamic color by usage
        if percent < 50: color = '#4CAF50'
        elif percent < 80: color = '#FFA726'
        else: color = '#EF5350'

        ax.pie(
            [percent, 100 - percent],
            colors=[color, '#dddddd'],
            startangle=90,
            autopct='%1.1f%%',
            wedgeprops={'width': 0.4}
        )
        ax.set_title("RAM Usage", fontsize=12)
        ax.axis('equal')

        status_label.config(text=f"RAM Usage: {percent:.1f}%")
        details_label.config(text=f"Used: {used_gb:.2f} GB  |  Total: {total_gb:.2f} GB")

        canvas.draw_idle()

    ani = FuncAnimation(fig, update, interval=1000, cache_frame_data=False)
    return ani


def system_info_panel(parent):
    """Display system name, OS version, and architecture."""
    frame = tk.Frame(parent)
    frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    title = tk.Label(frame, text="System Information", font=("Arial", 12, "bold"))
    title.pack(pady=(0, 6))

    # --- System details ---
    system_name = platform.node() or os.getenv('COMPUTERNAME') or "Unknown"
    os_name = platform.system()
    os_version = platform.version()
    arch = platform.machine()

    # --- Labels ---
    tk.Label(frame, text=f"💻 System Name: {system_name}", font=("Consolas", 11)).pack(anchor="w")
    tk.Label(frame, text=f"🧩 OS Version: {os_name} {os_version}", font=("Consolas", 11)).pack(anchor="w")
    tk.Label(frame, text=f"🏗 Architecture: {arch}", font=("Consolas", 11)).pack(anchor="w")

    return frame



# ------------------ Main Tkinter App ------------------ #
root = tk.Tk()
root.title("System Monitor")
root.geometry("800x800")

# Use GRID everywhere to avoid pack conflicts
root.grid_rowconfigure(0, weight=2)  # CPU row
root.grid_rowconfigure(1, weight=1)  # RAM row (new)
root.grid_rowconfigure(2, weight=2)  # Disks + Uptime
root.grid_rowconfigure(3, weight=2)  # Network
root.grid_rowconfigure(4, weight=2)  # Battery
root.grid_columnconfigure(0, weight=1)
root.grid_columnconfigure(1, weight=1)
root.grid_columnconfigure(2, weight=1)

# Row 0: CPU (spans all columns)
cpu_frame = tk.Frame(root, borderwidth=1, relief="groove")
cpu_frame.grid(row=0, column=0, columnspan=3, sticky="nsew", padx=6, pady=6)

# Row 1: RAM (spans all columns)

# Row 2: Disks (C: left), Uptime (middle), D: right
c_drive_frame = tk.Frame(root, borderwidth=1, relief="groove")
c_drive_frame.grid(row=1, column=0, sticky="nsew", padx=6, pady=6)

uptime_frame = tk.Frame(root, borderwidth=1, relief="groove")
uptime_frame.grid(row=1, column=1, sticky="nsew", padx=6, pady=6)

d_drive_frame = tk.Frame(root, borderwidth=1, relief="groove")
d_drive_frame.grid(row=1, column=2, sticky="nsew", padx=6, pady=6)

# Row 3: Network (span all)
network_frame = tk.Frame(root, borderwidth=1, relief="groove")
network_frame.grid(row=2, column=0, columnspan=3, sticky="nsew", padx=6, pady=6)

# Row 4: Battery (span all)
battery_frame = tk.Frame(root, borderwidth=1, relief="groove")
battery_frame.grid(row=3, column=0, columnspan=1, sticky="nsew", padx=6, pady=6)

system_info_frame = tk.Frame(root, borderwidth=1, relief="groove")
system_info_frame.grid(row=3, column=1, sticky="nsew", padx=6, pady=6)

ram_frame = tk.Frame(root, borderwidth=1, relief="groove")
ram_frame.grid(row=3, column=2, columnspan=1, sticky="nsew", padx=6, pady=6)

# Build charts/animations (keep references!)
cpu_anim = cpu_graph(cpu_frame)                # NEW
disk_graph(c_drive_frame, drive_path='C:\\')
disk_graph(d_drive_frame, drive_path='D:\\')
network_anim = network_graph(network_frame)
battery_anim = battery_donut_chart(battery_frame)
uptime_info(uptime_frame)
ram_anim = ram_panel(ram_frame)

system_info_panel(system_info_frame)

root.mainloop()
