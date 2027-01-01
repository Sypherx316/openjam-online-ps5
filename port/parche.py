"""Applies the PS5 changes to a fresh copy of the 3.0 engine (ReXGlue 0.13.1 plus our overlay).

usage: python3 -I parche.py <path of the copy>
Every replacement must be found, so a change of the sources cannot pass unnoticed.
"""
import pathlib
import sys

ROOT = pathlib.Path(sys.argv[1])
PS5 = "REX_PLATFORM_PS5"


def edit(name, old, new, count=1):
    path = ROOT / name
    text = path.read_text(encoding="utf-8")
    found = text.count(old)
    if found < 1 or (count and found != count):
        raise SystemExit(f"{name}: expected {count or 'some'} of {old!r}, found {found}")
    path.write_text(text.replace(old, new), encoding="utf-8")


# The console: Linux's code paths, with REX_PLATFORM_PS5 where it differs.
edit("include/rex/platform.h", "#elif defined(__gnu_linux__)\n",
     "#elif defined(__PROSPERO__)\n#define REX_PLATFORM_PS5 1\n#define REX_PLATFORM_LINUX 1\n"
     "#elif defined(__gnu_linux__)\n")
edit("include/rex/platform.h", "#ifndef REX_PLATFORM_LINUX\n",
     "#ifndef REX_PLATFORM_PS5\n#define REX_PLATFORM_PS5 0\n#endif\n#ifndef REX_PLATFORM_LINUX\n")

# libc++ 18 parses no floating point with from_chars: take the Mac path.
edit("include/rex/string/numeric.h", "#if REX_PLATFORM_MAC\n", f"#if REX_PLATFORM_MAC || {PS5}\n",
     count=0)
edit("include/rex/ppc/vec128.h", "#if REX_PLATFORM_MAC\n", f"#if REX_PLATFORM_MAC || {PS5}\n",
     count=0)

# The driver reports sparse buffers, which the console does not bind (see the shared memory): the
# buffer of a render scale above 1 is one plain allocation too.
edit("src/gpu/xenos/vulkan/texture_cache.cpp",
     "  if (vulkan_device->GetProperties().sparseResidencyBuffer &&\n"
     "      dfn.vkCreateBuffer(device, &buffer_create_info, nullptr, &scaled_resolve_buffer_) ==\n",
     f"  if (!{PS5} && vulkan_device->GetProperties().sparseResidencyBuffer &&\n"
     "      dfn.vkCreateBuffer(device, &buffer_create_info, nullptr, &scaled_resolve_buffer_) ==\n")

# No RenderDoc on the console.
for name in ("src/gpu/xenos/host/renderdoc_api.h", "src/gpu/xenos/host/renderdoc_api.cpp"):
    text = (ROOT / name).read_text(encoding="utf-8")
    text = text.replace("#if REX_PLATFORM_MAC", f"#if REX_PLATFORM_MAC || {PS5}")
    text = text.replace("#if !REX_PLATFORM_MAC", f"#if !(REX_PLATFORM_MAC || {PS5})")
    (ROOT / name).write_text(text, encoding="utf-8")

edit("src/gpu/xenos/host/renderdoc_api.h", "#include <rex/utility.h>\n",
     '#include <rex/utility.h>\n\n#include "gpu/xenos/xenos_export.h"\n')

# Registers in signal handlers.
for name in ("src/base/crash_posix.cpp", "src/base/exception_handler_posix.cpp"):
    path = ROOT / name
    text = path.read_text(encoding="utf-8")
    text = text.replace("const auto& gregs = ucontext->uc_mcontext.gregs;",
                        "const greg_t* gregs = REX_GREGS(ucontext->uc_mcontext);")
    text = text.replace("ucontext->uc_mcontext.gregs[", "REX_GREGS(ucontext->uc_mcontext)[")
    text = text.replace("mcontext.gregs[", "REX_GREGS(mcontext)[")
    text = text.replace("mcontext.fpregs->_xmm", "REX_XMM(mcontext)")
    text = text.replace("#include <rex/platform.h>\n",
                        "#include <rex/platform.h>\n#include <ps5_mcontext.h>\n", 1)
    if "ps5_mcontext.h" not in text:
        raise SystemExit(f"{name}: no place for the include")
    path.write_text(text, encoding="utf-8")

# No eventfd: the pipe the Mac build uses.
edit("src/base/threading_posix.cpp", "#include <sys/eventfd.h>",
     f"#if !{PS5}\n#include <sys/eventfd.h>\n#endif")
edit("src/base/threading_posix.cpp", "#if defined(__APPLE__)\n    int ends[2];",
     f"#if defined(__APPLE__) || {PS5}\n    int ends[2];")

# No iconv: Shift-JIS text passes through unchanged, as when a converter cannot be opened.
edit("src/base/utf8_posix.cpp", "#include <iconv.h>", f"#if !{PS5}\n#include <iconv.h>\n#endif")
edit("src/base/utf8_posix.cpp", "bool IsInvalidConverter(iconv_t converter) {",
     f"#if !{PS5}\nbool IsInvalidConverter(iconv_t converter) {{")
edit("src/base/utf8_posix.cpp", "  if (source.empty()) {\n    return {};\n  }\n  const iconv_t",
     f"#if {PS5}\n  return std::string(source);\n#else\n"
     "  if (source.empty()) {\n    return {};\n  }\n  const iconv_t")
edit("src/base/utf8_posix.cpp", "  iconv_close(converter);\n  return result;\n}",
     "  iconv_close(converter);\n  return result;\n#endif\n}")

edit("src/base/platform/env_posix.cpp", "#if REX_PLATFORM_MAC\nextern char** environ;",
     f"#if REX_PLATFORM_MAC || {PS5}\nextern \"C\" char** environ;")

edit("src/base/utf8_posix.cpp", "~std::uintptr_t{0};\n}\n", "~std::uintptr_t{0};\n}\n#endif\n")

# libc++ 18: spdlog's own string view does not convert to std::string_view here.
for field in ("logger_name", "payload"):
    edit("src/base/logger.cpp", f"                 message.{field},\n",
         f"                 std::string_view(message.{field}.data(), message.{field}.size()),\n")

# Threads: FreeBSD's names, and the Mac way of queueing a callback (no pthread_sigqueue).
THREADS = "src/base/threading_posix.cpp"
edit(THREADS, "#include <pthread.h>\n",
     f"#include <pthread.h>\n#if {PS5}\n#include <pthread_np.h>\n#include <sys/cpuset.h>\n"
     "using cpu_set_t = cpuset_t;\nextern \"C\" int scePthreadRename(pthread_t, const char*);\n#endif\n")
edit(THREADS, "  return static_cast<u32>(syscall(SYS_gettid));",
     f"#if {PS5}\n  return static_cast<u32>(pthread_getthreadid_np());\n#else\n"
     "  return static_cast<u32>(syscall(SYS_gettid));\n#endif")
# Names are only for logs and debuggers: none is read back on the console.
edit(THREADS, "      if (pthread_getname_np(thread_, result.data(), result.size() - 1) != 0) {\n"
              "        REX_ASSERT_ALWAYS();\n      }\n",
     f"#if !{PS5}\n      if (pthread_getname_np(thread_, result.data(), result.size() - 1) != 0) {{\n"
     "        REX_ASSERT_ALWAYS();\n      }\n#endif\n")
edit(THREADS, "      pthread_setname_np(thread_, std::string(name).c_str());\n",
     f"#if {PS5}\n      scePthreadRename(thread_, std::string(name).c_str());\n#else\n"
     "      pthread_setname_np(thread_, std::string(name).c_str());\n#endif\n")
edit(THREADS, "  pthread_setname_np(pthread_self(), std::string(name).c_str());\n",
     f"#if {PS5}\n  scePthreadRename(pthread_self(), std::string(name).c_str());\n#else\n"
     "  pthread_setname_np(pthread_self(), std::string(name).c_str());\n#endif\n")
edit(THREADS, "#if defined(__APPLE__)\n    // macOS has no sigqueue,",
     f"#if defined(__APPLE__) || {PS5}\n    // macOS has no sigqueue,")
edit(THREADS, "static_cast<u32>(thread_); }",
     "static_cast<u32>(reinterpret_cast<uintptr_t>(thread_)); }")

# libc++ 18 has no format_as: print the setting type as a number.
edit("src/xam/xam_user.cpp", 'data type {}", setting_type);',
     'data type {}", static_cast<u32>(setting_type));')

# Fibers: the console's makecontext answers EINVAL, so the switch is ours (compat/ps5_fiber.h).
THREAD_H = "include/rex/platform/thread.h"
edit(THREAD_H, "  ucontext_t context_{};\n",
     f"#if {PS5}\n  ps5_fiber_context context_{{}};\n#else\n  ucontext_t context_{{}};\n#endif\n")
edit(THREAD_H, "#include <rex/platform.h>\n",
     f"#include <rex/platform.h>\n#if {PS5}\n#include <ps5_fiber.h>\n#endif\n")
FIBER = "src/base/fiber_posix.cpp"
edit(FIBER, "  if (getcontext(&f->context_) == -1) {\n    return nullptr;\n  }\n  f->is_thread_fiber_",
     f"#if !{PS5}\n  if (getcontext(&f->context_) == -1) {{\n    return nullptr;\n  }}\n#endif\n  f->is_thread_fiber_")
begin = "  f->stack_.resize(stack_size);\n\n"
edit(FIBER, begin, begin + f"#if {PS5}\n  ps5_fiber_make(f->context_, f->stack_.data(), f->stack_.size(), &Fiber::Trampoline);\n#else\n")
edit(FIBER, "  makecontext(&f->context_, &Fiber::Trampoline, 0);\n",
     "  makecontext(&f->context_, &Fiber::Trampoline, 0);\n#endif\n")
# The entry of our switch must not return.
edit(FIBER, "  f->entry_(f->arg_);\n", f"  f->entry_(f->arg_);\n#if {PS5}\n  std::abort();\n#endif\n")
edit(FIBER, "#include <cassert>\n", "#include <cassert>\n#include <cstdlib>\n")
edit(FIBER, "  swapcontext(&from->context_, &target->context_);\n",
     f"#if {PS5}\n  ps5_fiber_swap(from->context_, target->context_);\n#else\n  swapcontext(&from->context_, &target->context_);\n#endif\n")

# Socket waits: no ppoll on the console, so the Mac loop.
def mac_poll_branch():
    path = ROOT / THREADS
    lines = path.read_text(encoding="utf-8").split("\n")
    at = next(n for n, line in enumerate(lines) if "const int ready = poll(fds.data()" in line)
    while not lines[at].startswith("#if"):
        at -= 1
    if lines[at] != '#if defined(__APPLE__)':
        raise SystemExit("socket wait: unexpected condition " + lines[at])
    lines[at] += f" || {PS5}"
    path.write_text("\n".join(lines), encoding="utf-8")


mac_poll_branch()

# No robust mutexes.
edit(THREADS, "#if REX_PLATFORM_LINUX\n    pthread_mutexattr_t attr;",
     f"#if REX_PLATFORM_LINUX && !{PS5}\n    pthread_mutexattr_t attr;")
edit(THREADS, "#if REX_PLATFORM_LINUX\n    auto native_mutex",
     f"#if REX_PLATFORM_LINUX && !{PS5}\n    auto native_mutex")

# The wake pipe that goes with the Mac wait: its members, its signalling and its closing.
def mac_wake_pipe():
    path = ROOT / THREADS
    lines = path.read_text(encoding="utf-8").split("\n")
    wanted = ["if (wake_read_ != -1) {", "SignalWake();", "/**", "void SignalWake() {"]
    found = []
    for at, line in enumerate(lines[:-1]):
        following = lines[at + 1].strip()
        if line.strip() == "#if defined(__APPLE__)" and following in wanted:
            # The doc comment form only counts for the block that declares WakeReadFD.
            if following == "/**" and "WakeReadFD" not in "\n".join(lines[at:at + 8]):
                continue
            lines[at] += f" || {PS5}"
            found.append(following)
    if sorted(found) != sorted(wanted):
        raise SystemExit(f"wake pipe: found {found}")
    path.write_text("\n".join(lines), encoding="utf-8")


mac_wake_pipe()

# Modules: the console loads no libraries of ours, so each one puts itself in a table at start-up
# and ModuleGroup::Load takes it from there by the name it reports.
MODULE_H = "include/rex/module.h"
edit(MODULE_H, "}  // namespace detail\n}  // namespace rex\n\n/**\n * Declares the interfaces a module class serves",
     "#if REX_PLATFORM_PS5\n"
     "/** A module linked into the program. */\n"
     "struct StaticModule {\n"
     "  CreateInterfaceFn create;\n"
     "};\n"
     "inline std::vector<StaticModule>& StaticModules() {\n"
     "  static std::vector<StaticModule> modules;\n"
     "  return modules;\n"
     "}\n"
     "#endif\n\n"
     "}  // namespace detail\n}  // namespace rex\n\n/**\n * Declares the interfaces a module class serves")
edit(MODULE_H, "#define REX_DECLARE_MODULE(ModuleClass)     ",
     "#if REX_PLATFORM_PS5\n"
     "#define REX_DECLARE_MODULE(ModuleClass)                                                \\\n"
     "  namespace {                                                                          \\\n"
     "  using ReXModuleType = ModuleClass;                                                   \\\n"
     "  ReXModuleType& ReXModuleInstance() {                                                 \\\n"
     "    static ModuleClass instance;                                                       \\\n"
     "    return instance;                                                                   \\\n"
     "  }                                                                                    \\\n"
     "  ::rex::IInterface* ReXModuleCreate(const char* name, ::rex::u32 version) {           \\\n"
     "    return ::rex::detail::CreateModuleInterface<ModuleClass>(ReXModuleInstance(), name, \\\n"
     "                                                             version);                 \\\n"
     "  }                                                                                    \\\n"
     "  [[maybe_unused]] const bool ReXModuleListed =                                        \\\n"
     "      (::rex::detail::StaticModules().push_back({&ReXModuleCreate}), true);            \\\n"
     "  }\n"
     "#else\n"
     "#define REX_DECLARE_MODULE(ModuleClass)     ")
edit(MODULE_H, "    return ::rex::detail::EnumerateModuleInterfaces(ReXModuleInstance(), out, capacity);          \\\n  }\n",
     "    return ::rex::detail::EnumerateModuleInterfaces(ReXModuleInstance(), out, capacity);          \\\n  }\n#endif\n")

GROUP = "src/base/module_group.cpp"
edit(GROUP, "  std::vector<std::filesystem::path> folders;\n  const std::filesystem::path file =\n",
     "#if REX_PLATFORM_PS5\n"
     "  if (std::ranges::any_of(state_->entries, [&](const std::unique_ptr<Entry>& entry) {\n"
     "        return entry->label == module_name;\n"
     "      })) {\n"
     "    return Ok();\n"
     "  }\n"
     "  for (const detail::StaticModule& linked : detail::StaticModules()) {\n"
     "    auto* module = static_cast<IModule*>(\n"
     "        linked.create(IModule::kInterface.name, IModule::kInterface.version));\n"
     "    if (module && module->GetName() == module_name) {\n"
     "      REXLOG_INFO(\"module '{}' is part of the program\", module_name);\n"
     "      return Add(*module);\n"
     "    }\n"
     "  }\n"
     "  return Err(ErrorCategory::kModule,\n"
     "             std::format(\"module '{}' is not linked into the program\", module_name));\n"
     "#endif\n"
     "  std::vector<std::filesystem::path> folders;\n  const std::filesystem::path file =\n")

# ---- Video: RADV is part of the program and draws straight to the display (VK_KHR_display) ----
INSTANCE = "src/gpu/xenos/host/vulkan/vulkan_instance.cpp"
edit(INSTANCE, "namespace rex::", f"#if {PS5}\n"
     'extern "C" VKAPI_ATTR PFN_vkVoidFunction VKAPI_CALL vk_icdGetInstanceProcAddr(VkInstance instance,\n'
     "                                                                             const char* name);\n"
     "#endif\n\nnamespace rex::", count=0) if False else None
text = (ROOT / INSTANCE).read_text(encoding="utf-8")
at = text.index("\nnamespace ")
text = (text[:at] + f"\n#if {PS5}\n"
        'extern "C" VKAPI_ATTR PFN_vkVoidFunction VKAPI_CALL vk_icdGetInstanceProcAddr(VkInstance instance,\n'
        "                                                                             const char* name);\n"
        "#endif\n" + text[at:])
(ROOT / INSTANCE).write_text(text, encoding="utf-8")
# No loader to open: take RADV's entry point.
edit(INSTANCE, "#else\n  loader_loaded = vulkan_instance->loader_.Load(kVulkanLoader);\n",
     f"#elif !{PS5}\n  loader_loaded = vulkan_instance->loader_.Load(kVulkanLoader);\n")
edit(INSTANCE, "#define REX_VK_LOAD_LOADER_FUNCTION(name) \\\n",
     f"#if {PS5}\n  ifn.vkGetInstanceProcAddr = reinterpret_cast<PFN_vkGetInstanceProcAddr>(\n"
     '      vk_icdGetInstanceProcAddr(VK_NULL_HANDLE, "vkGetInstanceProcAddr"));\n'
     "  if (!ifn.vkGetInstanceProcAddr) {\n    ifn.vkGetInstanceProcAddr = &vk_icdGetInstanceProcAddr;\n  }\n"
     "#else\n#define REX_VK_LOAD_LOADER_FUNCTION(name) \\\n")
edit(INSTANCE, "#undef REX_VK_LOAD_LOADER_FUNCTION\n", "#undef REX_VK_LOAD_LOADER_FUNCTION\n#endif\n")
# vkDestroyInstance can only be asked for once there is an instance.
edit(INSTANCE, "  if (instance_create_result == VK_ERROR_LAYER_NOT_PRESENT ||",
     "  if (instance_create_result == VK_ERROR_LAYER_NOT_PRESENT ||", count=1)
edit(INSTANCE, "#define REX_VK_FUNCTION_PROMOTED",
     f"#if {PS5}\n  ifn.vkDestroyInstance = reinterpret_cast<PFN_vkDestroyInstance>(\n"
     '      ifn.vkGetInstanceProcAddr(vulkan_instance->instance_, "vkDestroyInstance"));\n#endif\n'
     "#define REX_VK_FUNCTION_PROMOTED", count=0)
edit(INSTANCE, '    requested_extensions.emplace("VK_KHR_surface", &vulkan_instance->extensions_.ext_KHR_surface);\n',
     '    requested_extensions.emplace("VK_KHR_surface", &vulkan_instance->extensions_.ext_KHR_surface);\n'
     f"#if {PS5}\n"
     '    requested_extensions.emplace("VK_KHR_display", &vulkan_instance->extensions_.ext_KHR_display);\n'
     "#endif\n")
edit("src/gpu/xenos/host/vulkan/vulkan_instance.h", "    bool ext_KHR_surface = false;",
     "    bool ext_KHR_surface = false;\n    bool ext_KHR_display = false;")

PRESENTER = "src/gpu/xenos/host/vulkan/vulkan_presenter.cpp"
# The display takes the Wayland slot among the surface types: there is no Wayland here.
edit(PRESENTER, "  gpu::Surface::TypeFlags type_flags = 0;\n#if REX_PLATFORM_GNU_LINUX\n",
     "  gpu::Surface::TypeFlags type_flags = 0;\n"
     f"#if {PS5}\n  if (instance_extensions.ext_KHR_display) {{\n"
     "    type_flags |= gpu::Surface::kTypeFlagWaylandSurface;\n  }\n#endif\n"
     "#if REX_PLATFORM_GNU_LINUX\n")
edit(PRESENTER, "    switch (surface_type) {\n#if REX_PLATFORM_GNU_LINUX\n",
     "    switch (surface_type) {\n"
     f"#if {PS5}\n"
     "      case gpu::Surface::kTypeIndexWaylandSurface: {\n"
     "        vulkan_surface_create_result = CreateDisplaySurface(\n"
     "            ifn.vkGetInstanceProcAddr, instance, vulkan_device_->GetPhysicalDevice(),\n"
     "            &paint_context_.vulkan_surface);\n"
     "      } break;\n#endif\n"
     "#if REX_PLATFORM_GNU_LINUX\n")
text = (ROOT / PRESENTER).read_text(encoding="utf-8")
at = text.index("gpu::Surface::TypeFlags VulkanPresenter::GetSurfaceTypesSupportedByInstance(")
helper = f"""#if {PS5}
namespace {{

// The first mode of the first display, on plane 0, as radv_smoke.c does.
VkResult CreateDisplaySurface(PFN_vkGetInstanceProcAddr get, VkInstance instance,
                              VkPhysicalDevice physical_device, VkSurfaceKHR* surface) {{
  const auto displays = reinterpret_cast<PFN_vkGetPhysicalDeviceDisplayPropertiesKHR>(
      get(instance, "vkGetPhysicalDeviceDisplayPropertiesKHR"));
  const auto modes = reinterpret_cast<PFN_vkGetDisplayModePropertiesKHR>(
      get(instance, "vkGetDisplayModePropertiesKHR"));
  const auto create = reinterpret_cast<PFN_vkCreateDisplayPlaneSurfaceKHR>(
      get(instance, "vkCreateDisplayPlaneSurfaceKHR"));
  if (!displays || !modes || !create) {{
    return VK_ERROR_EXTENSION_NOT_PRESENT;
  }}
  VkDisplayPropertiesKHR display{{}};
  uint32_t count = 1;
  if (displays(physical_device, &count, &display) < 0 || !count) {{
    return VK_ERROR_INITIALIZATION_FAILED;
  }}
  VkDisplayModePropertiesKHR mode{{}};
  count = 1;
  if (modes(physical_device, display.display, &count, &mode) < 0 || !count) {{
    return VK_ERROR_INITIALIZATION_FAILED;
  }}
  VkDisplaySurfaceCreateInfoKHR info{{}};
  info.sType = VK_STRUCTURE_TYPE_DISPLAY_SURFACE_CREATE_INFO_KHR;
  info.displayMode = mode.displayMode;
  info.transform = VK_SURFACE_TRANSFORM_IDENTITY_BIT_KHR;
  info.alphaMode = VK_DISPLAY_PLANE_ALPHA_OPAQUE_BIT_KHR;
  info.imageExtent = mode.parameters.visibleRegion;
  return create(instance, &info, nullptr, surface);
}}

}}  // namespace
#endif

"""
(ROOT / PRESENTER).write_text(text[:at] + helper + text[at:], encoding="utf-8")

# The window has no system handle: report the display (see the presenter).
edit("src/ui/sdl3/sdl3_ui_driver.cpp",
     "  const SDL_PropertiesID props = SDL_GetWindowProperties(s.window);\n  if (void* hwnd",
     f"#if {PS5}\n  result.type = NativeWindow::Type::kWayland;\n  result.window = s.window;\n"
     "  result.display = s.window;\n  return result;\n#endif\n"
     "  const SDL_PropertiesID props = SDL_GetWindowProperties(s.window);\n  if (void* hwnd")

# SDL's empty video driver refuses a Vulkan window: SDL has no part in Vulkan here anyway.
edit("src/ui/sdl3/sdl3_ui_driver.cpp", "#if REX_PLATFORM_LINUX\n  if (config.vulkan_surface) {",
     f"#if REX_PLATFORM_LINUX && !{PS5}\n  if (config.vulkan_surface) {{")
# The boot log gets the reason when the window fails: the engine's message drops SDL's.
edit("src/ui/sdl3/sdl3_ui_driver.cpp", "  if (!s.window) {\n    return Err(ErrorCategory::kPlatform,\n",
     f"  if (!s.window) {{\n#if {PS5}\n    REXLOG_ERROR(\"SDL_CreateWindow failed: {{}}\", SDL_GetError());\n#endif\n"
     "    return Err(ErrorCategory::kPlatform,\n")

# On the console SDL's "dummy" driver is the real one: the display is opened through Vulkan.
edit("src/ui/sdl3/sdl3_ui_driver.cpp", 'return driver && std::strcmp(driver, "dummy") != 0;',
     f'#if {PS5}\n  return driver != nullptr;\n#else\n  return driver && std::strcmp(driver, "dummy") != 0;\n#endif')

# ---- Guest memory: the console's shm_open views would come out of the small "flexible" memory,
# so the views are made of direct memory (ps5platform/shm.h), inside one reserved range.
POSIX_MEMORY = "src/base/memory_posix.cpp"
edit(POSIX_MEMORY, "void* AllocFixed(void* base_address, size_t length, AllocationType allocation_type,\n",
     "#if REX_PLATFORM_PS5\n"
     "namespace {\n"
     "constexpr int kPs5FirstHandle = 0x50000;\n"
     "ps5_shm g_ps5_backing[4];\n"
     "int g_ps5_backings = 0;\n"
     "struct Ps5View {\n"
     "  uintptr_t start;\n"
     "  size_t length;\n"
     "};\n"
     "Ps5View g_ps5_views[32];\n"
     "// Inside a view the pages are already there: committing and releasing only protect them.\n"
     "bool InPs5View(const void* address) {\n"
     "  const auto at = reinterpret_cast<uintptr_t>(address);\n"
     "  for (const Ps5View& view : g_ps5_views) {\n"
     "    if (view.length && at >= view.start && at - view.start < view.length) {\n"
     "      return true;\n"
     "    }\n"
     "  }\n"
     "  return false;\n"
     "}\n"
     "}  // namespace\n"
     "#endif\n\n"
     "void* AllocFixed(void* base_address, size_t length, AllocationType allocation_type,\n")
edit(POSIX_MEMORY, "  int flags = MAP_PRIVATE | MAP_ANONYMOUS;\n",
     "#if REX_PLATFORM_PS5\n"
     "  if (base_address && InPs5View(base_address)) {\n"
     "    if (allocation_type == AllocationType::kReserve) {\n"
     "      return base_address;\n"
     "    }\n"
     "    return mprotect(base_address, length, prot_requested) == 0 ? base_address : nullptr;\n"
     "  }\n"
     "#endif\n\n"
     "  int flags = MAP_PRIVATE | MAP_ANONYMOUS;\n")
edit(POSIX_MEMORY, "bool DeallocFixed(void* base_address, size_t length, DeallocationType deallocation_type) {\n",
     "bool DeallocFixed(void* base_address, size_t length, DeallocationType deallocation_type) {\n"
     "#if REX_PLATFORM_PS5\n"
     "  if (InPs5View(base_address)) {\n"
     "    return mprotect(base_address, length, PROT_NONE) == 0;\n"
     "  }\n"
     "#endif\n")
edit(POSIX_MEMORY, "  int oflag;\n  switch (access) {\n",
     "#if REX_PLATFORM_PS5\n"
     "  if (g_ps5_backings == 4) {\n"
     "    return kFileMappingHandleInvalid;\n"
     "  }\n"
     "  const int result = ps5_shm_create(length, &g_ps5_backing[g_ps5_backings]);\n"
     "  if (result != 0) {\n"
     "    REXSYS_ERROR(\"ps5_shm_create(0x{:X}) failed with 0x{:08X}\", length, static_cast<u32>(result));\n"
     "    return kFileMappingHandleInvalid;\n"
     "  }\n"
     "  return kPs5FirstHandle + g_ps5_backings++;\n"
     "#endif\n"
     "  int oflag;\n  switch (access) {\n")
edit(POSIX_MEMORY, "void CloseFileMappingHandle(FileMappingHandle handle, const std::filesystem::path& path) {\n",
     "void CloseFileMappingHandle(FileMappingHandle handle, const std::filesystem::path& path) {\n"
     "#if REX_PLATFORM_PS5\n"
     "  if (handle >= kPs5FirstHandle && handle < kPs5FirstHandle + g_ps5_backings) {\n"
     "    ps5_shm_destroy(&g_ps5_backing[handle - kPs5FirstHandle]);\n"
     "    return;\n"
     "  }\n"
     "#endif\n")
edit(POSIX_MEMORY, "  int flags = MAP_SHARED;\n",
     "#if REX_PLATFORM_PS5\n"
     "  if (handle < kPs5FirstHandle || handle >= kPs5FirstHandle + g_ps5_backings) {\n"
     "    return nullptr;\n"
     "  }\n"
     "  int protection = 0;\n"
     "  if (access != PageAccess::kNoAccess) {\n"
     "    protection = PS5_SHM_READ;\n"
     "    if (access == PageAccess::kReadWrite || access == PageAccess::kExecuteReadWrite) {\n"
     "      protection |= PS5_SHM_WRITE;\n"
     "    }\n"
     "  }\n"
     "  void* view = nullptr;\n"
     "  const int mapped = ps5_shm_map(&g_ps5_backing[handle - kPs5FirstHandle], file_offset, length,\n"
     "                                 base_address, protection, base_address ? PS5_SHM_FIXED : 0, &view);\n"
     "  if (mapped != 0) {\n"
     "    REXSYS_ERROR(\"ps5_shm_map({}, 0x{:X}) failed with 0x{:08X}\", base_address, length,\n"
     "                 static_cast<u32>(mapped));\n"
     "    return nullptr;\n"
     "  }\n"
     "  for (Ps5View& slot : g_ps5_views) {\n"
     "    if (!slot.length) {\n"
     "      slot = {reinterpret_cast<uintptr_t>(view), length};\n"
     "      break;\n"
     "    }\n"
     "  }\n"
     "  return view;\n"
     "#endif\n"
     "  int flags = MAP_SHARED;\n")
edit(POSIX_MEMORY, "  return munmap(base_address, length) == 0;\n}\n\n}  // namespace memory",
     "#if REX_PLATFORM_PS5\n"
     "  for (Ps5View& slot : g_ps5_views) {\n"
     "    if (slot.length && slot.start == reinterpret_cast<uintptr_t>(base_address)) {\n"
     "      slot = {};\n"
     "      return ps5_shm_unmap(base_address, length, PS5_SHM_KEEP_RESERVED) == 0;\n"
     "    }\n"
     "  }\n"
     "#endif\n"
     "  return munmap(base_address, length) == 0;\n}\n\n}  // namespace memory")
edit(POSIX_MEMORY, '#include "base/memory_posix.h"\n',
     '#include "base/memory_posix.h"\n#if REX_PLATFORM_PS5\n#include <ps5platform/shm.h>\n#endif\n')

GUEST_MEMORY = "src/kernel/memory.cpp"
edit(GUEST_MEMORY, "  mapping_base_ = 0;\n  for (size_t n = 32; n < 64; n++) {\n",
     "  mapping_base_ = 0;\n"
     "#if REX_PLATFORM_PS5\n"
     "  // A fixed map replaces whatever is there, so the range is reserved first. The console\n"
     "  // accepts this hint with a 2 MB alignment (probe, 28 Dec); 4 GB alignment it refuses.\n"
     "  void* reserved = nullptr;\n"
     "  if (ps5_vrange_reserve(mapping_size, reinterpret_cast<void*>(uintptr_t{0x1000000000}), 0x200000,\n"
     "                         &reserved) == 0 &&\n"
     "      !MapViews(static_cast<u8*>(reserved))) {\n"
     "    mapping_base_ = static_cast<u8*>(reserved);\n"
     "  }\n"
     "  for (size_t n = 64; n < 64; n++) {\n"
     "#else\n"
     "  for (size_t n = 32; n < 64; n++) {\n"
     "#endif\n")
edit(GUEST_MEMORY, "#include <algorithm>\n",
     "#include <rex/platform.h>\n#if REX_PLATFORM_PS5\n#include <ps5platform/shm.h>\n#endif\n#include <algorithm>\n")

# ---- A write to a protected page is SIGBUS on the console, as on macOS ----
HANDLER = "src/base/exception_handler_posix.cpp"
BOTH = f"#if REX_PLATFORM_MAC || {PS5}\n"
for before in ("struct sigaction g_original_sigbus_handler;", "    case SIGBUS:\n      return &g_original_sigbus_handler;",
               "    if (sigaction(SIGBUS, &signal_handler", "      if (sigaction(SIGBUS, &g_original_sigbus_handler"):
    edit(HANDLER, "#if REX_PLATFORM_MAC\n" + before, BOTH + before)
edit(HANDLER, "#if !REX_PLATFORM_MAC\n      REX_UNHANDLED_CASE(signal_number);",
     f"#if !(REX_PLATFORM_MAC || {PS5})\n      REX_UNHANDLED_CASE(signal_number);")

# ---- Thread stacks: libkernel takes them from the small flexible memory, so the engine's 16 MiB
# fail after a few threads. Asked for less than 2 MiB, the SDK gives each one 2 MiB of direct memory.
edit("src/base/threading_posix.cpp", "    if (pthread_attr_setstacksize(&attr, params.stack_size) != 0) {\n",
     f"#if {PS5}\n    params.stack_size = std::min<size_t>(params.stack_size, 1024 * 1024);\n#endif\n"
     "    if (pthread_attr_setstacksize(&attr, params.stack_size) != 0) {\n")

# ---- The clock: the ticks are nanoseconds, so the frequency is 1e9. The engine takes it from
# clock_getres, which on the console is not 1 ns, and the game ran far too fast (28 Dec).
edit("src/base/clock_posix.cpp", "#else\n  timespec res;\n  int error = clock_getres(CLOCK_MONOTONIC, &res);\n",
     f"#elif {PS5}\n  return 1000000000ull;\n#else\n  timespec res;\n  int error = clock_getres(CLOCK_MONOTONIC, &res);\n")

# ---- Online: the settings file is beside the program; a relative name is looked up elsewhere.
edit("src/xam/online/online_config.cpp", 'std::ifstream ini("openjam_online.ini");',
     f'std::ifstream ini({PS5} ? "/app0/openjam_online.ini" : "openjam_online.ini");')

# ---- Exit: a game thread still running cannot be forced to stop here (the unwinder cannot cross
# the signal frame, 28 Dec), and the app is closing: close it at once.
WAIT = "src/kernel/thread_wait.h"
edit(WAIT, "namespace rex::kernel {\n",
     f"#if {PS5}\nextern \"C\" [[noreturn]] void openjam_ps5_close();\n#endif\n\nnamespace rex::kernel {{\n")
edit(WAIT, "      thread->ForceStop();\n",
     f"#if {PS5}\n      openjam_ps5_close();\n#else\n      thread->ForceStop();\n#endif\n")

# ---- Crash at an invalid call (28 Dec): say who made it (link register, registers, guest stack).
edit("src/ppc/kernel_hook.cpp", "void InvalidFunctionTrap(PPCContext& ctx, u8* /*base*/) {\n",
     "void InvalidFunctionTrap(PPCContext& ctx, u8* base) {\n"
     f"#if {PS5}\n"
     "  REXCPU_ERROR(\"invalid call: lr 0x{:08X} ctr 0x{:08X} r1 0x{:08X} r3 0x{:08X} r4 0x{:08X} r11 0x{:08X}\",\n"
     "               u32(ctx.lr), ctx.ctr.u32, ctx.r1.u32, ctx.r3.u32, ctx.r4.u32, ctx.r11.u32);\n"
     "  const auto word = [base](u32 at) { return __builtin_bswap32(*reinterpret_cast<const u32*>(base + at)); };\n"
     "  u32 sp = ctx.r1.u32;\n"
     "  for (int i = 0; i < 12 && sp >= 0x70000000u && sp < 0x80000000u; ++i) {\n"
     "    const u32 up = word(sp);\n"
     "    if (up <= sp || up - sp > 0x100000u) break;\n"
     "    REXCPU_ERROR(\"invalid call: from 0x{:08X}\", word(up - 8));\n"
     "    sp = up;\n"
     "  }\n"
     "#endif\n")

# Controllers three and four do not play online: the joystick driver asks how many sessions are open.
edit("src/xam/app/xgi_app.cpp", "namespace rex {\n",
     """extern "C" volatile int openjam_ps5_online;  // port/sdl/ps5_joystick.c

namespace rex {
""")
edit("src/xam/app/xgi_app.cpp", "            g_sessions[session_ptr] = OnlineSession{session_id};\n",
     "            g_sessions[session_ptr] = OnlineSession{session_id};\n"
     "            openjam_ps5_online = static_cast<int>(g_sessions.size());\n")
edit("src/xam/app/xgi_app.cpp", "          if (it != g_sessions.begin()) g_sessions.erase(--it);\n",
     "          if (it != g_sessions.begin()) g_sessions.erase(--it);\n"
     "          openjam_ps5_online = static_cast<int>(g_sessions.size());\n")

# ---- A refused key: the engine gives up after three tries (the server counts every one) ----
edit("src/xam/online/live_api.cpp",
     '  if (!Send("register", "POST", "/players", body, nullptr)) g_registered = false;\n',
     '  const int code = HttpRequest(cfg.server_host, cfg.api_port, "POST", "/players", body, nullptr);\n'
     '  REXXAM_INFO("Online register POST /players -> HTTP {}", code);\n'
     '  static std::atomic<int> refused{0};\n'
     '  if ((code < 200 || code >= 300) && !(code == 401 && ++refused >= 3)) g_registered = false;\n')
