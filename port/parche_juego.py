"""PS5 changes to the game's own sources. Only the files listed are copied and patched; the
originals are only read. compilar.py takes these copies instead of the originals.

usage (in WSL): python3 -I parche_juego.py
"""
import pathlib

SRC = pathlib.Path("/root/openjam/openjam/src")  # read only
OUT = pathlib.Path("/root/openjam-ps5/game/src")
texts = {}


def edit(name, old, new):
    text = texts.get(name) or (SRC / name).read_text(encoding="utf-8")
    found = text.count(old)
    if found != 1:
        raise SystemExit(f"{name}: expected 1 of {old!r}, found {found}")
    texts[name] = text.replace(old, new)


# Chat panel: clicking the left stick mutes and unmutes your own microphone.
edit("voice.h", "int NbaVoiceState();\n",
     "int NbaVoiceState();\n// Mute / unmute your own microphone (left stick click in the panel).\n"
     "void NbaVoiceToggleMic();\n")
edit("voice.cpp", "int NbaVoiceState() {\n",
     """void NbaVoiceToggleMic() {
  Voice& v = V();
  if (!v.loaded || !v.enabled) return;
  v.mode = v.mode == NbaVoiceMode::kOn || !v.mic ? NbaVoiceMode::kMuted : NbaVoiceMode::kOn;
  v.flash_until = ImGui::GetTime() + 3.0;
  REXLOG_INFO("voice: mode {}", v.mode == NbaVoiceMode::kOn ? "mic open" : "muted");
}

int NbaVoiceState() {
""")

edit("friends.cpp", "kY = 0x8000, kLB = 0x0100;", "kY = 0x8000, kLB = 0x0100, kLS = 0x0040;")
edit("friends.cpp", "    if (typing_) {\n      OskPad(pressed);\n",
     "    if (pressed & kLS) NbaVoiceToggleMic();\n    if (typing_) {\n      OskPad(pressed);\n")
# The "F10" next to the chip becomes a left stick icon.
edit("friends.cpp", '      Text(dl, fit, NbaTextFont(), 11, right - 94, 25, kQuiet, "F10", 2);\n',
     """      const char* chip = voice == 0 ? "Mic on" : voice == 1 ? "Mic off" : "Voice off";
      const float ix = right - 18 - (Width(fit, NbaTextFont(), 13, chip) + 18.0f) - 18.0f;
      dl->AddCircleFilled(fit.at(ix, 31), 12.0f * fit.s, kRowIdle);
      dl->AddCircle(fit.at(ix, 31), 12.0f * fit.s, kQuiet, 0, 1.5f * fit.s);
      dl->AddCircle(fit.at(ix, 31), 9.0f * fit.s, kEdge, 0, 1.0f * fit.s);
      Text(dl, fit, NbaTextFont(), 11, ix, 25, kName, "LS", 1);
""")

# The console gives no /proc command line: without this each mod saved into the base game's folder
# (28-dic). boot/ps5_boot.cpp leaves the chosen folder in OPENJAM_ROOT.
edit("host.cpp", "#else\n  std::ifstream in(\"/proc/self/cmdline\", std::ios::binary);\n",
     "#elif defined(__PROSPERO__)\n  out.push_back(\"/app0/eboot.bin\");\n"
     "  if (const char* root = std::getenv(\"OPENJAM_ROOT\")) {\n"
     "    out.push_back(std::string(\"--game_data_root=\") + root);\n  }\n"
     "#else\n  std::ifstream in(\"/proc/self/cmdline\", std::ios::binary);\n")

# PlayStation button art (make_ps_buttons.py) lives beside the program and counts with any mod
# loaded; a mod's own dlc_textures still wins.
edit("dds_textures.cpp", """  const std::filesystem::path dir = std::filesystem::path(root) / "dlc_textures";
  if (!std::filesystem::is_directory(dir, ec)) {
    return;
  }
  for (const auto& entry : std::filesystem::directory_iterator(dir, ec)) {
""", """  const std::filesystem::path dir = std::filesystem::path(root) / "dlc_textures";
  std::vector<std::filesystem::directory_entry> entries;
  for (const auto& from : {dir, std::filesystem::path("/app0/dlc_textures")}) {
    if (!std::filesystem::is_directory(from, ec)) continue;
    for (const auto& entry : std::filesystem::directory_iterator(from, ec)) entries.push_back(entry);
  }
  for (const auto& entry : entries) {
""")

# DIAGNOSTIC (28-dic), remove once solved: every Y press writes to boot.log why the mod list
# would or would not take it.
edit("apt_trace.cpp", "bool NbaFrontEndOnMainMenu() {\n",
     """void NbaMenuAges(long long* menu_ms, long long* frame_ms) {
  const uint64_t menu = g_menu_seen.load(std::memory_order_relaxed);
  const uint64_t frame = g_frame_seen.load(std::memory_order_relaxed);
  const uint64_t now = NbaNowMs();
  *menu_ms = menu ? static_cast<long long>(now - menu) : -1;
  *frame_ms = frame ? static_cast<long long>(now - frame) : -1;
}

bool NbaFrontEndOnMainMenu() {
""")
edit("mod_picker.cpp", "bool NbaModPickerPad(uint16_t buttons, uint8_t left_trigger) {\n",
     """void NbaMenuAges(long long* menu_ms, long long* frame_ms);  // apt_trace.cpp

bool NbaModPickerPad(uint16_t buttons, uint8_t left_trigger) {
  {
    static std::atomic<bool> held{false};
    const bool y = (buttons & kY) != 0;
    if (y && !held.exchange(true)) {
      long long menu = 0, frame = 0;
      NbaMenuAges(&menu, &frame);
      // Its own file: boot.log starts over on every launch, and picking a mod restarts.
      if (std::FILE* log = std::fopen("/data/openjam/y.log", "a")) {
        std::fprintf(log,
                     "%lld Y menu_ms %lld frame_ms %lld mods %d open %d own_pad %d friends %d "
                     "trophies %d swallow %d lt %d\\n",
                     static_cast<long long>(std::time(nullptr)), menu, frame, int(g_any.load()),
                     int(g_open.load()), int(g_own_pad.load()), int(NbaFriendsOpen()),
                     int(NbaTrophiesOpen()), int(g_swallow.load()), int(left_trigger));
        std::fclose(log);
      }
    }
    if (!y) held.store(false);
  }
""")
edit("mod_picker.cpp", '#include "trophies.h"\n', '#include "trophies.h"\n#include <cstdio>\n#include <ctime>\n')

# No keyboard on the console: the Controls screen keeps only the game's own picture, without the
# "F1 Keyboard + Mouse" prompt.
edit("apt_trace.cpp", "    NbaControlsScreenEntered();\n", "")

# Mods need no mods.list on the console: every folder in /app0/mods is offered, named by its mod.txt.
edit("mod_swap.cpp", "bool NbaModList(std::vector<NbaMod>* mods, size_t* active) {\n",
     """#ifdef __PROSPERO__
static bool ScanMods(std::vector<NbaMod>* mods) {
  std::error_code error;
  for (const auto& entry : std::filesystem::directory_iterator("/app0/mods", error)) {
    if (!std::filesystem::exists(entry.path() / "data", error)) continue;
    const std::string folder = entry.path().filename().string();
    NbaMod m{folder, "/app0/mods/" + folder, folder, "", "", ""};
    std::ifstream in(entry.path() / "mod.txt");
    std::string line;
    while (std::getline(in, line)) {
      const size_t equals = line.find('=');
      if (equals == std::string::npos) continue;
      const std::string key = Trim(line.substr(0, equals));
      const std::string value = Trim(line.substr(equals + 1));
      if (value.empty()) continue;
      if (key == "name") m.name = value;
      if (key == "version") m.version = value;
      if (key == "author") m.author = value;
      if (key == "files") m.files = value;
    }
    mods->push_back(m);
  }
  if (mods->empty()) return false;
  std::sort(mods->begin(), mods->end(),
            [](const NbaMod& a, const NbaMod& b) { return a.id < b.id; });
  mods->insert(mods->begin(), NbaMod{"base", "/app0", "Base game", "", "", ""});
  return true;
}
#endif
bool NbaModList(std::vector<NbaMod>* mods, size_t* active) {
""")
edit("mod_swap.cpp", "  if (root.empty() || !ReadList(root, mods, &id)) {\n",
     "#ifdef __PROSPERO__\n  if (root.empty() || !ScanMods(mods)) {\n#else\n"
     "  if (root.empty() || !ReadList(root, mods, &id)) {\n#endif\n")
edit("mod_swap.cpp", "#include <cstdio>\n", "#include <algorithm>\n#include <cstdio>\n")

OUT.mkdir(parents=True, exist_ok=True)
for name, text in texts.items():
    out = OUT / name
    if not out.exists() or out.read_text(encoding="utf-8") != text:
        out.write_text(text, encoding="utf-8")
print(f"game files patched: {', '.join(sorted(texts))}")
