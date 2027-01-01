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


# The "R3" next to the chip becomes a right stick icon.
edit("friends.cpp", '      Text(dl, fit, NbaTextFont(), 11, right - 94, 25, kQuiet, "R3", 2);\n',
     """      const char* chip = voice == 0 ? "Mic on" : voice == 1 ? "Mic off" : "Voice off";
      const float ix = right - 18 - (Width(fit, NbaTextFont(), 13, chip) + 18.0f) - 18.0f;
      dl->AddCircleFilled(fit.at(ix, 31), 12.0f * fit.s, kRowIdle);
      dl->AddCircle(fit.at(ix, 31), 12.0f * fit.s, kQuiet, 0, 1.5f * fit.s);
      dl->AddCircle(fit.at(ix, 31), 9.0f * fit.s, kEdge, 0, 1.0f * fit.s);
      Text(dl, fit, NbaTextFont(), 11, ix, 25, kName, "R3", 1);
""")

# The console gives no /proc command line: without this each mod saved into the base game's folder
# (28 Dec). boot/ps5_boot.cpp leaves the chosen folder in OPENJAM_ROOT.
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

# The mod list reads the controller on its own, and while it did, what the game read was ignored: Y
# went dead after a long stay online. Both readings now count.
edit("mod_picker.cpp", "bool NbaModPickerPad(uint16_t buttons, uint8_t left_trigger) {\n",
     """namespace {
std::atomic<uint16_t> g_pad_reader{0};
std::atomic<uint16_t> g_pad_game{0};
}
static bool NbaModPickerApply();

bool NbaModPickerPad(uint16_t buttons, uint8_t left_trigger) {
""")
edit("mod_picker.cpp", """  bool mine = g_own_pad.load(std::memory_order_relaxed)
                  ? g_open.load(std::memory_order_relaxed)
                  : NbaModPickerFeed(buttons, left_trigger);
""", """  g_pad_game.store(buttons, std::memory_order_relaxed);
  const bool fed = NbaModPickerApply();
  bool mine = g_open.load(std::memory_order_relaxed) || fed;
""")
edit("mod_picker.cpp", "bool NbaModPickerFeed(uint16_t buttons, uint8_t left_trigger) {\n  (void)left_trigger;\n",
     """bool NbaModPickerFeed(uint16_t buttons, uint8_t left_trigger) {
  (void)left_trigger;
  g_pad_reader.store(buttons, std::memory_order_relaxed);
  return NbaModPickerApply();
}

static bool NbaModPickerApply() {
  static std::mutex input;
  std::lock_guard<std::mutex> guard(input);
  const uint16_t reader = g_pad_reader.load(std::memory_order_relaxed);
  const uint16_t game = g_pad_game.load(std::memory_order_relaxed);
  const uint16_t buttons = uint16_t(reader | game);
""")
edit("mod_picker.cpp", "    // The same button both ways.\n",
     """    // The same button both ways.
    REXLOG_INFO("mods: Y, reader {:04x} game {:04x} open {}", reader, game, was_open);
""")

# No keyboard on the console: the Controls screen keeps only the game's own picture, without the
# "F1 Keyboard + Mouse" prompt.
edit("apt_trace.cpp", "    NbaControlsScreenEntered();\n", "")

# PlayStation buttons in the port's own panels. ps_glyphs.h draws the marks \001 cross, \002 circle,
# \003 square, \004 triangle inside a line of text.
def swap(name, old, new, count=1):
    text = texts.get(name) or (SRC / name).read_text(encoding="utf-8")
    found = text.count(old)
    if found != count:
        raise SystemExit(f"{name}: expected {count} of {old!r}, found {found}")
    texts[name] = text.replace(old, new)


texts["ps_glyphs.h"] = (pathlib.Path(__file__).parent / "ps_glyphs.h").read_text(encoding="utf-8")

F = "friends.cpp"
swap(F, '#include "friends.h"\n', '#include "friends.h"\n#include "ps_glyphs.h"\n')
swap(F, "return font->CalcTextSizeA(size * fit.s, FLT_MAX, 0.0f, text.c_str()).x / fit.s;",
     "return PsWidth(font, size * fit.s, text) / fit.s;")
swap(F, "const float w = font->CalcTextSizeA(size * fit.s, FLT_MAX, 0.0f, text.c_str()).x / fit.s;",
     "const float w = PsWidth(font, size * fit.s, text) / fit.s;")
swap(F, "dl->AddText(font, size * fit.s, fit.at(x, y), color, text.c_str());",
     "PsText(dl, font, size * fit.s, fit.at(x, y), color, text);")
swap(F, 'keys + "B / Esc: close"', r'keys + "\002 close"')
for old, new, count in (
    ('"A / Enter: unblock"', r'"\001 unblock"', 1),
    ('"A / Enter: accept     X / Del: decline"', r'"\001 accept     \003 decline"', 2),
    ('"A / Enter: cancel the match"', r'"\001 cancel the match"', 1),
    ('"A: invite to play   X: join room   Start: invite to room   RB / T: message"',
     r'"\001 invite to play   \003 join room   Options: invite to room   R1: message"', 1),
    ('"A: invite to play   X / Start: invite to room   RB / T: message"',
     r'"\001 invite to play   \003 / Options: invite to room   R1: message"', 1),
    ('"A / Enter: send friend request"', r'"\001 send friend request"', 1),
    ('"A / Enter: type their username"', r'"\001 type their username"', 1),
    ('"X / Del: kick from the room"', r'"\003 kick from the room"', 1),
    ('"A / Enter: write in the chat"', r'"\001 write in the chat"', 1),
    ('A / Enter: make it private"', r'\001 make it private"', 1),
    ('A / Enter: make it public"', r'\001 make it public"', 1),
    ('"A / Enter: leave the room"', r'"\001 leave the room"', 1),
    ('"A / Enter: play with another account"', r'"\001 play with another account"', 1),
    ('"A / Enter: switch user     B / Esc: close" : "B / Esc: close"', r'"\001 switch user     \002 close" : "\002 close"', 1),
    ('"A / Enter: choose     B / Esc: decline"', r'"\001 choose     \002 decline"', 1),
    ('"B / Esc: cancel"', r'"\002 cancel"', 1),
    ('"X on the main menu (F8 on keyboard)"', r'"\003 on the main menu"', 1),
    ('"X on the main menu or RB+X to answer (F8 on keyboard)"', r'"\003 on the main menu or R1+\003 to answer"', 1),
    ('"RB+X to answer (F8 on keyboard)"', r'"R1+\003 to answer"', 1),
    ('"A: type   X: delete   Y: space   Start: send   B: back"',
     r'"\001 type   \003 delete   \004 space   Options: send   \002 back"', 1),
    ('      Text(dl, fit, NbaTextFont(), 13, mid, 700, kQuiet, "Keyboard: type, Enter sends, Esc goes back", 1);\n',
     "", 1),
    ('"Left / Right: tabs     B / Esc: close"', r'"Left / Right: tabs     \002 close"', 1),
    ('"Press Y again to block "', r'"Press \004 again to block "', 1),
    ('"Press X again to kick "', r'"Press \003 again to kick "', 1),
    ('"Y: block     "', r'"\004 block     "', 1),
    ('"LB / M: mute     "', '"L1: mute     "', 1),
    ('"A Accept"', r'"\001 Accept"', 3),
    ('"Friends tab: X or Start invites a friend"', r'"Friends tab: \003 or Options invites a friend"', 1),
    ('X joins it."', r'\003 joins it."', 1),
    ('"A Cancel"', r'"\001 Cancel"', 1),
    ('"X Join"', r'"\003 Join"', 1),
    ('"A Invite"', r'"\001 Invite"', 1),
    ('"A Add"', r'"\001 Add"', 1),
    ('"A Unblock"', r'"\001 Unblock"', 1),
):
    swap(F, old, new, count)

swap("trophies.cpp", '#include "trophies.h"\n', '#include "trophies.h"\n#include "ps_glyphs.h"\n')

T = "trophies.cpp"
swap(T, "float width = font->CalcTextSizeA(size * s, FLT_MAX, 0.0f, line.c_str()).x / s;",
     "float width = PsWidth(font, size * s, line) / s;")
swap(T, "dl->AddText(font, size * s, at(x, y), color, line.c_str());", "PsText(dl, font, size * s, at(x, y), color, line);")
swap(T, '"B / Esc: close"', r'"\002 close"')

# The "stopped responding" screen.
W = "watchdog.cpp"
swap(W, '"Starting again in %d...      A to do it now      "\n                  "B to keep waiting"',
     r'"Starting again in %d...      \001 to do it now      "' + "\n                  " + r'"\002 to keep waiting"')
swap(W, "dl->AddText(f, mid, ImVec2(tl.x + pad, y), kQuiet, foot);", "PsText(dl, f, mid, ImVec2(tl.x + pad, y), kQuiet, foot);")
first = texts[W].index("#include")
texts[W] = texts[W][:first] + '#include "ps_glyphs.h"\n' + texts[W][first:]

# Accounts ("Who's playing?" and the two questions before the game starts).
A = "account_screen.cpp"
swap(A, '#include "account_screen.h"\n', '#include "account_screen.h"\n#include "ps_glyphs.h"\n')
swap(A, "const float w = font->CalcTextSizeA(size * fit_.s, FLT_MAX, 0.0f, text.c_str()).x / fit_.s;",
     "const float w = PsWidth(font, size * fit_.s, text) / fit_.s;")
swap(A, "ImGui::GetForegroundDrawList()->AddText(font, size * fit_.s, fit_.at(x - w * 0.5f, y), color, text.c_str());",
     "PsText(ImGui::GetForegroundDrawList(), font, size * fit_.s, fit_.at(x - w * 0.5f, y), color, text);")
swap(A, '"Press X again to forget "', r'"Press \003 again to forget "')
swap(A, '" added. Press A to play as "', r'" added. Press \001 to play as "')
swap(A, '"Left / Right: pick one     A / Enter: confirm"', r'"Left / Right: pick one     \001 confirm"', 2)
swap(A, '"A / Enter: choose     X / Del: forget     B / Esc: back"', r'"\001 choose     \003 forget     \002 back"')
swap(A, '"A: type   X: delete   Y: caps   Start: next   B: back"',
     r'"\001 type   \003 delete   \004 caps   Options: next   \002 back"')
swap(A, '"A: type   X: delete   Y: caps   Start: sign in   B: back"',
     r'"\001 type   \003 delete   \004 caps   Options: sign in   \002 back"')
swap(A, '        Text(small, 15, 640, 664, kQuiet, "Keyboard: type, Enter goes on, Esc goes back");\n', "")
swap(A, '"A / Enter: switch anyway     B / Esc: cancel"', r'"\001 switch anyway     \002 cancel"')

# The console's random numbers, and rmdir for empty folders (the game takes one for a damaged save).
swap("accounts.cpp", "    std::random_device random;\n", "")
swap("accounts.cpp", "random() & 0xFFFF, random() & 0xFFFF, random() & 0xFFFF);",
     "arc4random() & 0xFFFF, arc4random() & 0xFFFF, arc4random() & 0xFFFF);")
swap("accounts.cpp", "#include <random>\n", "#include <stdlib.h>\n")

swap("accounts.cpp", "#include <system_error>\n#include <thread>\n",
     "#include <system_error>\n#include <thread>\n#include <unistd.h>\n")
swap("accounts.cpp", "    fs::remove(base / dir, ec);\n", "    if (rmdir((base / dir).c_str()) != 0) return;\n")
swap("accounts.cpp", "if (fs::is_empty(dir, busy) && !busy) fs::remove(dir, busy);",
     "if (fs::is_empty(dir, busy) && !busy) rmdir(dir.c_str());")

# ---- Three account details (31 Dec), PS5 only ----
# 1) A refused key or "Play offline" left no sync at all, so changing user always said the progress
# could not be uploaded. The state of the last sync is still read, and compared with what is here.
S = "save_sync.cpp"
swap(S, "Sync* g_sync = nullptr;  // never destroyed: the watcher may outlive main\n",
     "Sync* g_sync = nullptr;  // never destroyed: the watcher may outlive main\n"
     "Sync* g_unsynced = nullptr;  // it could not start: only to tell whether anything is waiting\n")
swap(S, "  const Reply r = Call(s, \"estado\", UnlockField(s, mine));\n",
     "  if (g_rejected || g_elsewhere) return false;  // no more tries with a refused key\n"
     "  const Reply r = Call(s, \"estado\", UnlockField(s, mine));\n")
swap(S, "  if (g_elsewhere) return;\n  std::string user, password;\n", "  std::string user, password;\n")
swap(S, "    delete s;  // next launch tries again\n", "    g_unsynced = s;  // next launch tries again\n")
swap(S, "  Sync* s = g_sync;\n  if (!s) return false;\n",
     "  Sync* s = g_sync;\n"
     "  if (!s) {\n"
     "    if (!g_unsynced) return false;\n"
     "    const Progress waiting = ReadProgress(*g_unsynced);\n"
     "    return !waiting.found() || waiting.hash == g_unsynced->hash;\n"
     "  }\n")

# 2) Asked for the password before the game starts, one press of circle plays offline (it took three:
# to the name, to the list, out). Reached from the list, one press goes back to it.
swap(A, "  void AskPassword(const std::string& user) {\n",
     "  void AskPassword(const std::string& user) {\n"
     "    renewing_ = true;\n"
     "    from_list_ = screen_ == Screen::kList;\n")
swap(A, "  void Close() {\n", "  void Close() {\n    renewing_ = false;\n")
swap(A, "  void Leave() {\n    message_.clear();\n    typed_.clear();\n",
     "  void Leave() {\n"
     "    message_.clear();\n"
     "    typed_.clear();\n"
     "    if (screen_ == Screen::kPassword && renewing_) {\n"
     "      renewing_ = false;\n"
     "      if (from_list_) {\n"
     "        Show(Screen::kList);\n"
     "      } else {\n"
     "        Close();\n"
     "      }\n"
     "      return;\n"
     "    }\n")
swap(A, "  bool draining_ = false, caps_ = false;\n",
     "  bool draining_ = false, caps_ = false, renewing_ = false, from_list_ = false;\n")
swap(A, r'"\001 type   \003 delete   \004 caps   Options: sign in   \002 back"',
     r'renewing_ && !from_list_ ? "\001 type   \003 delete   \004 caps   Options: sign in   \002 play offline"'
     "\n                       "
     r': "\001 type   \003 delete   \004 caps   Options: sign in   \002 back"')

swap(A, "  void Switch() {\n", "  void Switch() {\n    renewing_ = false;\n")

# 3) A refused key is not sent again and again (the server locks the address after 30). The engine's
# own sign in is limited in parche.py.
swap("friends.cpp", "    if (token.empty()) {\n      const int code = Post(\"/amigos\"",
     "    if (token.empty() && NbaAccountRejected()) {\n"
     "      SetProblem(\"Saved key not accepted: switch user.\");\n"
     "      pause = seconds(2);\n"
     "      continue;\n"
     "    }\n"
     "    if (token.empty()) {\n      const int code = Post(\"/amigos\"")

OUT.mkdir(parents=True, exist_ok=True)
for name, text in texts.items():
    out = OUT / name
    if not out.exists() or out.read_text(encoding="utf-8") != text:
        out.write_text(text, encoding="utf-8")
print(f"game files patched: {', '.join(sorted(texts))}")
