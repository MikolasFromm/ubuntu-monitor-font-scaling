# ubuntu-monitor-font-scaling

Automatically adjusts GNOME's **text scaling factor** whenever your monitor configuration changes — no restart required.

## Why font scaling instead of fractional display scaling?

GNOME's built-in fractional scaling (e.g. 125 %, 150 %) works by rendering the desktop at a higher resolution and then downscaling the composited image. This keeps every UI element pixel-perfect but has a real energy cost: the GPU continuously composites a larger framebuffer than the physical pixel count.

**Font scaling** (`org.gnome.desktop.interface text-scaling-factor`) is almost cost-free by comparison: it only tells GTK and other toolkits to render text at a different size, leaving the compositor framebuffer at native resolution.

The trade-off is small: button chrome and other fixed-size UI elements stay at their original physical size, while most readable content — text, icons that respect the font scale, app content areas — scales proportionally. In practice this is barely noticeable and well worth the energy savings, especially on battery.

## How it works

A small Python daemon subscribes to `org.gnome.Mutter.DisplayConfig`'s `MonitorsChanged` D-Bus signal. Every time the monitor layout changes (lid open/close, external monitor plugged in/out), the daemon reads the current set of active monitor product names and looks them up in a user-defined rule table to pick the right scaling factor.

```
Monitor layout change
        │
        ▼
 Mutter D-Bus signal
        │
        ▼
 monitor_watchdog.py
        │  look up frozenset of active product names
        ▼
 SCALE_RULES table  ──→  gsettings text-scaling-factor
```

## Requirements

- Ubuntu 22.04+ (or any distro running GNOME with Mutter)
- Python 3 with `python3-gi` (PyGObject) — already installed by default on Ubuntu Desktop

## Installation

### 1. Discover your monitor product names

Run the watchdog once in a terminal and plug/unplug your monitors. The printed lines show the product strings Mutter uses:

```
Active displays: {'Dell U2723QE', 'Built-in display'}, applying scale: 0.75
```

### 2. Edit the rule table

Open `monitor_watchdog.py` and update `SCALE_RULES`:

```python
SCALE_RULES = {
    frozenset(["Dell U2723QE"]): 1.0,                       # external 4K only → no scaling
    frozenset(["Dell U2723QE", "Built-in display"]): 0.75,  # 4K + laptop screen → scale down
}

DEFAULT_SCALE = 0.75   # fallback when no rule matches
```

Each key is a `frozenset` of product name strings; the value is the `text-scaling-factor` to apply (e.g. `0.75`, `1.0`, `1.25`).

### 3. Install the watchdog script

```bash
cp monitor_watchdog.py ~/.local/bin/monitor_watchdog.py
chmod +x ~/.local/bin/monitor_watchdog.py
```

### 4. Install and enable the systemd user service

```bash
cp monitor_font_scaler.service ~/.config/systemd/user/monitor_font_scaler.service
systemctl --user daemon-reload
systemctl --user enable --now monitor_font_scaler.service
```

Check it is running:

```bash
systemctl --user status monitor_font_scaler.service
journalctl --user -u monitor_font_scaler.service -f
```

## Uninstall

```bash
systemctl --user disable --now monitor_font_scaler.service
rm ~/.config/systemd/user/monitor_font_scaler.service
rm ~/.local/bin/monitor_watchdog.py
systemctl --user daemon-reload
# reset scaling to 1.0 if desired:
gsettings set org.gnome.desktop.interface text-scaling-factor 1.0
```

## License

MIT
