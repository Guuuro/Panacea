-- Personal Hyprland overrides for Panacea (preserved across updates)

-- ---- Hardware Decode, Wayland Browser & Java Swing Env ----
hl.env("LIBVA_DRIVER_NAME", "radeonsi")
hl.env("MOZ_ENABLE_WAYLAND", "1")
hl.env("_JAVA_AWT_WM_NONREPARENTING", "1")

-- ---- Hardware Monitors + Off-Screen AI-SANDBOX ----
hl.monitor({ output = "eDP-1",  mode = "1920x1080@180", position = "0x0",        scale = 1 })
hl.monitor({ output = "LVDS-1", mode = "1366x768@60",   position = "0x0",        scale = 1 })
hl.monitor({ output = "desc:Toshiba America Info Systems Inc TOSHIBA-TV 0x01010101", mode = "preferred", position = "auto", scale = 1 })
hl.monitor({ output = "DP-1",   mode = "1920x1080@60",  position = "auto",       scale = 1, mirror = "LVDS-1" })
hl.monitor({ output = "DP-2",   mode = "1920x1080@60",  position = "auto",       scale = 1, mirror = "LVDS-1" })
hl.monitor({ output = "AI-SANDBOX", mode = "1920x1080@60", position = "10000x10000", scale = 1 })
hl.workspace_rule({ workspace = "99", monitor = "AI-SANDBOX", default = true })

-- ---- CachyOS / Sober Gaming Frame Pacing & Snappy Input ----
hl.config({
    input = {
        kb_layout    = "us",
        kb_variant   = "",
        kb_options   = "",
        repeat_rate  = 50,
        repeat_delay = 250,
    },
    misc = {
        vrr                       = 2,
        render_unfocused_fps      = 60,
        on_focus_under_fullscreen = 2,
        anr_missed_pings          = 20,
    },
    render = {
        direct_scanout = 2,
    },
    cursor = {
        -- Display is driven by AMD 740M iGPU; keep hardware cursor auto.
        no_hardware_cursors = 2,
    },
})

hl.device({
    name = "elan0524:00-04f3:3215-touchpad",
    natural_scroll = true,
})

-- ---- Personal Keybinds ----
local HOME = os.getenv("HOME")
local QS = "qs -c " .. HOME .. "/.config/panacea ipc call pill "

-- Tap Super alone -> Panacea launcher (alongside Super+Space)
hl.bind("SUPER + Super_L", hl.dsp.exec_cmd(QS .. "launcher"), { release = true })
-- Toggle Island AI Chat directly (auto-focused to type immediately)
hl.bind("SUPER + C", hl.dsp.exec_cmd(QS .. "chat"))

-- Force-kill stubborn windows that ignore WM_DELETE_WINDOW (e.g. ONLYOFFICE / frozen games)
hl.bind("SUPER + SHIFT + Q", hl.dsp.exec_cmd("sh -c 'pid=$(hyprctl -j activewindow | jq -r \".pid // empty\"); [ -n \"$pid\" ] && [ \"$pid\" -gt 1 ] && kill -9 \"$pid\"'"))

-- Fullscreen toggle with a brief transient island toast ("Fullscreen ON / OFF")
hl.bind("SUPER + F", function()
    hl.dispatch(hl.dsp.window.fullscreen({ mode = "fullscreen", action = "toggle" }))
    hl.exec_cmd("sh -c 'sleep 0.05; fs=$(hyprctl -j activewindow | jq -r \".fullscreen // 0\"); if [ \"$fs\" != \"0\" ]; then lbl=\"Fullscreen ON\"; else lbl=\"Fullscreen OFF\"; fi; notify-send -u low -t 1100 -h boolean:transient:true -h string:x-canonical-private-synchronous:fullscreen \"$lbl\"'")
end)

-- Window cycling
hl.bind("ALT + Tab",         hl.dsp.window.cycle_next())
hl.bind("ALT + SHIFT + Tab", hl.dsp.window.cycle_next({ next = false }))

-- Special Workspaces: Discord/ZapZap (Super+D), Spotify (Super+M), Scratch (Super+S)
hl.bind("SUPER + D",         hl.dsp.workspace.toggle_special("communication"))
hl.bind("SUPER + SHIFT + D", hl.dsp.window.move({ workspace = "special:communication" }))
hl.bind("SUPER + M", function()
    if #hl.get_windows({ class = "Spotify" }) > 0 then
        hl.dispatch(hl.dsp.workspace.toggle_special("spotify"))
    else
        hl.exec_cmd("spotify")
    end
end)
hl.bind("SUPER + SHIFT + S", hl.dsp.window.move({ workspace = "special:magic" }))

-- Laptop Fn brightness keys, OCR & Autoclicker
hl.bind("XF86Calculator",  hl.dsp.exec_cmd(HOME .. "/.local/bin/smart_brightness.sh up"),   { locked = true, repeating = true })
hl.bind("XF86Explorer",    hl.dsp.exec_cmd(HOME .. "/.local/bin/smart_brightness.sh down"), { locked = true, repeating = true })
hl.bind("XF86MyComputer",  hl.dsp.exec_cmd(HOME .. "/.local/bin/smart_brightness.sh down"), { locked = true, repeating = true })
hl.bind("SUPER + ALT + T", hl.dsp.exec_cmd(HOME .. "/.local/bin/ocr-shot"))
hl.bind("Page_Up",         hl.dsp.exec_cmd(HOME .. "/.local/bin/autoclicker"))

-- ---- Personal Gaming & Communication Window Rules ----
hl.window_rule({
    name   = "browsers-no-vrr",
    match  = { class = "(?i)^(zen|zen-browser|zen-alpha|firefox|chromium|brave-browser)$" },
    no_vrr = true,
})
hl.window_rule({
    name      = "comm-special-workspace",
    match     = { class = "(?i)^(discord|vesktop|zapzap|com\\.rtosta\\.zapzap)$" },
    workspace = "special:communication",
})
hl.window_rule({
    name      = "spotify-special-workspace",
    match     = { class = "^(Spotify|spotify)$" },
    workspace = "special:spotify",
})
hl.window_rule({
    name             = "games-keep-rendering-unfocused",
    match            = { class = "(?i)^(steam_app_.*|steam_proton|.*\\.exe.*|sober|org\\.vinegarhq\\.Sober|gamescope|lutris|heroic|wine|Wine|net\\.lutris\\..*|com\\.heroicgameslauncher\\..*|nadare|io\\.github\\.frostlinuxdev\\.Nadare)$" },
    render_unfocused = true,
    idle_inhibit     = "always",
})
hl.window_rule({
    name       = "games-auto-fullscreen",
    match      = { class = "(?i)^(sober|org\\.vinegarhq\\.Sober|steam_app_.*|gamescope)$" },
    fullscreen = true,
})
hl.window_rule({
    name   = "sober-no-vrr",
    match  = { class = "(?i)^(sober|org\\.vinegarhq\\.Sober)$" },
    no_vrr = true,
})
hl.window_rule({
    name   = "game-webviews-float",
    match  = { title = "(?i).*(ZFGameBrowser|KRSDK|GRYPHLINK|WebView|HoYo|Account.*Login|Event.*Web).*" },
    float  = true,
    center = true,
})
hl.window_rule({
    name     = "fischflow-overlay-float",
    match    = { class = "^(python3|main\\.py)$", title = "^main\\.py$" },
    float    = true,
    pin      = true,
    no_focus = true,
})
hl.window_rule({
    name  = "fischflow-gui-float",
    match = { title = "^FischFlow.*" },
    float = true,
})
