#!/usr/bin/env python3

from gi.repository import Gio, GLib

BUS_NAME = "org.gnome.Mutter.DisplayConfig"
OBJECT_PATH = "/org/gnome/Mutter/DisplayConfig"
IFACE = "org.gnome.Mutter.DisplayConfig"

# Map frozensets of active monitor product names to a text-scaling-factor.
# Run `monitor_watchdog.py --list` (or check journalctl output) to discover
# the product strings for your own monitors.
SCALE_RULES = {
    frozenset(["Dell U2723QE"]): 1.0,                          # external 4K only
    frozenset(["Dell U2723QE", "Built-in display"]): 0.75,     # 4K + laptop screen
}

DEFAULT_SCALE = 0.75


def get_active_displays(proxy):
    result = proxy.call_sync(
        "GetCurrentState",
        None,
        Gio.DBusCallFlags.NONE,
        -1,
        None,
    )

    unpacked = result.unpack()
    # [0]=serial, [1]=all connected monitors, [2]=active logical monitors, [3]=properties
    logical_monitors = unpacked[2]

    active = set()
    for lm in logical_monitors:
        # logical monitor tuple: (x, y, scale, transform, primary, monitor_refs, properties)
        for ref in lm[5]:
            # monitor ref tuple: (connector, vendor, product, serial, properties)
            product = ref[2]
            active.add(product)

    return active


def apply_scale(active):
    scale = SCALE_RULES.get(frozenset(active), DEFAULT_SCALE)
    print(f"Active displays: {active}, applying scale: {scale}")
    Gio.Settings.new("org.gnome.desktop.interface").set_double(
        "text-scaling-factor", scale
    )


def on_monitors_changed(proxy, sender_name, signal_name, parameters):
    try:
        active = get_active_displays(proxy)
        apply_scale(active)
    except Exception as e:
        print(f"Error handling monitor change: {e}")


def main():
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)

    proxy = Gio.DBusProxy.new_sync(
        bus,
        Gio.DBusProxyFlags.NONE,
        None,
        BUS_NAME,
        OBJECT_PATH,
        IFACE,
        None,
    )

    proxy.connect("g-signal", on_monitors_changed)

    print("Monitor watchdog running (listening to Mutter)...")

    # apply immediately on start, then react to every subsequent change
    active = get_active_displays(proxy)
    apply_scale(active)

    GLib.MainLoop().run()


if __name__ == "__main__":
    main()
