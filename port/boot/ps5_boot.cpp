// What the console needs around the program's start, without touching the game's code:
// a boot log, the working folder and the executable's path.
// Linked with --wrap on main, getcwd, readlink, stat and lstat.
#include <arpa/inet.h>
#include <fcntl.h>
#include <netdb.h>
#include <netinet/in.h>
#include <pthread.h>
#include <signal.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <ucontext.h>
#include <time.h>
#include <unistd.h>

#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <exception>
#include <initializer_list>

namespace {

constexpr char kFolder[] = "/data/openjam";
constexpr char kLog[] = "/data/openjam/boot.log";
constexpr char kTitle[] = "/app0";  // the title's folder: the game files go beside eboot.bin
constexpr char kExecutable[] = "/app0/eboot.bin";
// Where the program's own code is loaded (its ELF addresses plus 0x400000).
constexpr uint64_t kCodeStart = 0x400000;
constexpr uint64_t kCodeEnd = 0x400000 + 0x6000000;

int g_log = 2;

// To the file's own descriptor: on the console, writes to 2 did not reach it after dup2 (28-dic).
void say(const char* text) {
  (void)!write(g_log, text, strlen(text));
  fsync(g_log);
}

// The code addresses on a stack, in the order they are found: the callers, nearest first.
void say_stack(const uint64_t* stack) {
  char line[80];
  int found = 0;
  for (int slot = 0; stack && slot < 4096 && found < 40; ++slot) {
    const uint64_t value = stack[slot];
    if (value >= kCodeStart && value < kCodeEnd) {
      snprintf(line, sizeof(line), "boot: stack %d 0x%llx\n", slot,
               static_cast<unsigned long long>(value));
      say(line);
      ++found;
    }
  }
}

// The first fatal signal is reported with the code addresses found on its stack (the caller of a
// jump into nowhere is the first of them); after it the signals get their default action back, so
// the console ends the process instead of looping here.
void on_fatal(int signal_number, siginfo_t* info, void* context) {
  for (int number : {SIGSEGV, SIGBUS, SIGILL, SIGFPE, SIGABRT, SIGSYS}) {
    signal(number, SIG_DFL);
  }
  char line[200];
  auto* uc = static_cast<ucontext_t*>(context);
  const auto here = static_cast<unsigned long long>(reinterpret_cast<uintptr_t>(&say));
  snprintf(line, sizeof(line), "boot: signal %d at %p, rip 0x%llx, say at 0x%llx\n", signal_number,
           info->si_addr, static_cast<unsigned long long>(uc->uc_mcontext.mc_rip), here);
  say(line);
  // In the thread clean-up r14 is the record being run: its destructor, object and next one.
  const auto r14 = static_cast<uint64_t>(uc->uc_mcontext.mc_r14);
  snprintf(line, sizeof(line), "boot: thread %p, r14 0x%llx, rdi 0x%llx\n",
           static_cast<void*>(pthread_self()), static_cast<unsigned long long>(r14),
           static_cast<unsigned long long>(uc->uc_mcontext.mc_rdi));
  say(line);
  if (r14 > 0x10000 && r14 % 8 == 0) {
    const auto* record = reinterpret_cast<const unsigned long long*>(r14);
    snprintf(line, sizeof(line), "boot: record 0x%llx 0x%llx 0x%llx\n", record[0], record[1],
             record[2]);
    say(line);
  }
  say_stack(reinterpret_cast<const uint64_t*>(uc->uc_mcontext.mc_rsp));
}

void on_terminate() {
  if (auto current = std::current_exception()) {
    try {
      std::rethrow_exception(current);
    } catch (const std::exception& error) {
      say("boot: terminate, ");
      say(error.what());
      say("\n");
    } catch (...) {
      say("boot: terminate, unknown exception\n");
    }
  }
  _exit(70);
}

extern "C" int sceSystemServiceHideSplashScreen(void);

// While the port is being brought up: tells a program that hangs from one that was ended.
void* heartbeat(void*) {
  for (unsigned seconds = 2;; seconds += 2) {
    sleep(2);
    char line[48];
    snprintf(line, sizeof(line), "boot: alive %us\n", seconds);
    say(line);
    // With pic0/pic1 installed the console covers the game until the program says to remove them.
    if (seconds <= 6) {
      sceSystemServiceHideSplashScreen();
    }
    if (seconds >= 14400) {
      return nullptr;
    }
  }
}

void set_identity() {
  char xuid[20] = {};
  const int saved = open("/data/openjam/xuid.txt", O_RDONLY);
  const bool have = saved >= 0 && read(saved, xuid, 16) == 16;
  if (saved >= 0) {
    close(saved);
  }
  if (!have) {
    snprintf(xuid, sizeof(xuid), "00090000%08X", static_cast<unsigned>(arc4random()));
    const int file = open("/data/openjam/xuid.txt", O_WRONLY | O_CREAT | O_TRUNC, 0666);
    if (file >= 0) {
      (void)!write(file, xuid, 16);
      close(file);
    }
  }
  setenv("OPENJAM_XUID", xuid, 1);
}

// Before every other constructor, so that a failure among them is in the log too.
__attribute__((constructor(101))) void open_log() {
  mkdir(kFolder, 0777);
  const int log = open(kLog, O_WRONLY | O_CREAT | O_TRUNC | O_APPEND, 0666);
  if (log >= 0) {
    g_log = log;
    dup2(log, 1);
    dup2(log, 2);
  }
  say("boot: constructors start\n");
  struct sigaction action{};
  action.sa_sigaction = on_fatal;
  action.sa_flags = SA_SIGINFO;
  sigemptyset(&action.sa_mask);
  for (int number : {SIGSEGV, SIGBUS, SIGILL, SIGFPE, SIGABRT, SIGSYS}) {
    sigaction(number, &action, nullptr);
  }
  std::set_terminate(on_terminate);
  setenv("HOME", kFolder, 1);
  set_identity();
  // SDL picks its empty video driver only when asked for by name; drawing goes straight to
  // the display through Vulkan.
  setenv("SDL_VIDEO_DRIVER", "dummy", 1);
}

}  // namespace

extern "C" {

int __real_main(int argc, char** argv);
int sceSystemServiceLoadExec(const char* path, char* const argv[]);
int __real___cxa_atexit(void (*destructor)(void*), void* object, void* module);

// Leaving through exit() runs teardown that crashes on the console, which shows it as an error: ask
// the system to close the app instead, and wait for it to do so.
[[noreturn]] static void close_app(int status) {
  fflush(nullptr);
  char line[64];
  const int asked = sceSystemServiceLoadExec("exit", nullptr);
  snprintf(line, sizeof(line), "boot: close asked, 0x%08x\n", static_cast<unsigned>(asked));
  say(line);
  if (asked == 0) {
    for (;;) {
      sleep(1);
    }
  }
  _Exit(status);
}

// For the engine, when a game thread does not stop on the way out.
extern "C" [[noreturn]] void openjam_ps5_close() {
  say("boot: a game thread is still running, closing now\n");
  close_app(0);
}

// Who asks the program to end: a start that fails this way says nothing by itself.
void __wrap_exit(int status) {
  char line[64];
  snprintf(line, sizeof(line), "boot: exit(%d) called\n", status);
  say(line);
  say_stack(static_cast<const uint64_t*>(__builtin_frame_address(0)));
  close_app(status);
}

// A destructor outside the program's code crashed the exit (28-dic): who registers it.
int __wrap___cxa_atexit(void (*destructor)(void*), void* object, void* module) {
  const auto address = reinterpret_cast<uint64_t>(destructor);
  if (address < kCodeStart || address >= kCodeEnd) {
    char line[80];
    snprintf(line, sizeof(line), "boot: destructor at 0x%llx registered\n",
             static_cast<unsigned long long>(address));
    say(line);
    say_stack(static_cast<const uint64_t*>(__builtin_frame_address(0)));
  }
  return __real___cxa_atexit(destructor, object, module);
}

// Nothing is destroyed when a thread ends: running the SDK's list of thread_local destructors
// jumped to a broken record (28-dic). Skipped to get the start further; each ended thread leaks
// its thread_local objects until the cause is fixed.
int __wrap___cxa_thread_atexit(void (*)(void*), void*, void*) { return 0; }

// The console has no pathconf, and std::filesystem::current_path calls it (28-dic).
long __wrap_pathconf(const char*, int) { return 1024; }

// Nor these (all the C functions the console leaves empty, listed 28-dic).
int __wrap_isatty(int) { return 0; }
int __wrap_fork() {
  errno = ENOSYS;
  return -1;
}
int __wrap_setsid() {
  errno = ENOSYS;
  return -1;
}
int __wrap_link(const char*, const char*) {
  errno = ENOSYS;
  return -1;
}
int __wrap_mkstemp(char* name) {
  const size_t length = name ? strlen(name) : 0;
  if (length < 6 || strcmp(name + length - 6, "XXXXXX") != 0) {
    errno = EINVAL;
    return -1;
  }
  static const char kLetters[] = "abcdefghijklmnopqrstuvwxyz0123456789";
  for (int attempt = 0; attempt < 100; ++attempt) {
    for (size_t i = length - 6; i < length; ++i) {
      name[i] = kLetters[arc4random() % (sizeof(kLetters) - 1)];
    }
    const int file = open(name, O_RDWR | O_CREAT | O_EXCL, 0600);
    if (file >= 0 || errno != EEXIST) {
      return file;
    }
  }
  return -1;
}

// The SDK's getaddrinfo always fails. Numeric IPv4 addresses (and localhost) are answered here;
// names would need the console's resolver.
static int lookup(const char* node, const char* service, const addrinfo* hints, addrinfo** result) {
  struct Answer {
    addrinfo info;
    sockaddr_in address;
  };
  in_addr host{};
  if (!node) {
    host.s_addr = htonl(hints && (hints->ai_flags & AI_PASSIVE) ? INADDR_ANY : INADDR_LOOPBACK);
  } else if (strcmp(node, "localhost") == 0) {
    host.s_addr = htonl(INADDR_LOOPBACK);
  } else if (inet_pton(AF_INET, node, &host) != 1) {
    say("boot: no name lookup on the console yet, use the server's IP address\n");
    return EAI_NONAME;
  }
  auto* answer = static_cast<Answer*>(calloc(1, sizeof(Answer)));
  if (!answer) {
    return EAI_MEMORY;
  }
  answer->address.sin_len = sizeof(sockaddr_in);
  answer->address.sin_family = AF_INET;
  answer->address.sin_port = htons(service ? static_cast<uint16_t>(atoi(service)) : 0);
  answer->address.sin_addr = host;
  answer->info.ai_family = AF_INET;
  answer->info.ai_socktype = hints && hints->ai_socktype ? hints->ai_socktype : SOCK_STREAM;
  answer->info.ai_protocol = hints ? hints->ai_protocol : 0;
  answer->info.ai_addrlen = sizeof(sockaddr_in);
  answer->info.ai_addr = reinterpret_cast<sockaddr*>(&answer->address);
  *result = &answer->info;
  return 0;
}
int __wrap_getaddrinfo(const char* node, const char* service, const addrinfo* hints, addrinfo** result) {
  return lookup(node, service, hints, result);
}
int __wrap_ps5_getaddrinfo(const char* node, const char* service, const addrinfo* hints, addrinfo** result) {
  return lookup(node, service, hints, result);
}
void __wrap_freeaddrinfo(addrinfo* list) { free(list); }
void __wrap_ps5_freeaddrinfo(addrinfo* list) { free(list); }

ssize_t __real_readlink(const char* path, char* buffer, size_t size);
int __real_stat(const char* path, struct stat* status);
int __real_lstat(const char* path, struct stat* status);

// The console answers EINVAL for an empty path where Linux answers ENOENT, and the
// filesystem library throws on anything but "does not exist".
int __wrap_stat(const char* path, struct stat* status) {
  if (path && !*path) {
    errno = ENOENT;
    return -1;
  }
  return __real_stat(path, status);
}

int __wrap_lstat(const char* path, struct stat* status) {
  if (path && !*path) {
    errno = ENOENT;
    return -1;
  }
  return __real_lstat(path, status);
}

int __wrap_main(int argc, char** argv) {
  // The C streams do not follow dup2 on the console, so they are opened on the log themselves.
  if (!freopen(kLog, "a", stdout) || !freopen(kLog, "a", stderr)) {
    say("boot: the C streams did not open on the log\n");
  }
  setvbuf(stdout, nullptr, _IOLBF, 0);
  setvbuf(stderr, nullptr, _IONBF, 0);
  say("boot: main reached\n");
  pthread_t beat;
  if (pthread_create(&beat, nullptr, heartbeat, nullptr) == 0) {
    pthread_detach(beat);
  }
  struct timespec resolution{};
  clock_getres(CLOCK_MONOTONIC, &resolution);
  char clock_line[64];
  snprintf(clock_line, sizeof(clock_line), "boot: clock resolution %ld ns\n", resolution.tv_nsec);
  say(clock_line);
  struct stat found{};
  say(stat("/app0/default.xex", &found) == 0 ? "boot: game files found\n"
                                              : "boot: no default.xex in /app0\n");
  // While the port is being brought up every engine line is written at once: a failed start
  // lost the last ones.
  static char flush[] = "--log.flush_level=trace";
  // The console's GPU driver: one plain buffer for the 360's memory, no sparse binding; and the
  // game leaves the type of its texture fetch constants unset (both as in elripalda's PS5 port).
  static char sparse[] = "--gpu.vulkan.sparse_shared_memory=false";
  static char fetch[] = "--gpu.xenos.allow_invalid_fetch_constants=true";
  static char* arguments[20];
  int count = 0;
  for (; count < argc && count < 14; ++count) {
    arguments[count] = argv[count];
  }
  if (count == 0) {
    static char name[] = "/app0/eboot.bin";
    arguments[count++] = name;
  }
  arguments[count++] = flush;
  arguments[count++] = sparse;
  arguments[count++] = fetch;
  static char root[512] = "--game_data_root=";
  const size_t prefix = strlen(root);
  const int chosen = open("/data/openjam/mod.txt", O_RDONLY);
  if (chosen >= 0) {
    const ssize_t length = read(chosen, root + prefix, sizeof(root) - prefix - 20);
    close(chosen);
    if (length > 0) {
      strcpy(root + prefix + length, "/default.xex");
      struct stat there{};
      if (stat(root + prefix, &there) == 0) {
        root[prefix + length] = 0;
        arguments[count++] = root;
        setenv("OPENJAM_ROOT", root + prefix, 1);  // the game asks which folder (saves)
        say("boot: playing from the chosen mod folder\n");
      }
    }
  }
  const int status = __real_main(count, arguments);
  char line[64];
  snprintf(line, sizeof(line), "boot: main returned %d\n", status);
  say(line);
  close_app(status);
}

// The console ends the process inside the real getcwd (probe, 28-dic).
char* __wrap_getcwd(char* buffer, size_t size) {
  if (!buffer) {
    return strdup(kTitle);
  }
  if (size < sizeof(kTitle)) {
    errno = ERANGE;
    return nullptr;
  }
  memcpy(buffer, kTitle, sizeof(kTitle));
  return buffer;
}

// There is no /proc: the game and the engine ask it where the executable is.
ssize_t __wrap_readlink(const char* path, char* buffer, size_t size) {
  if (strcmp(path, "/proc/self/exe") != 0) {
    return __real_readlink(path, buffer, size);
  }
  size_t length = sizeof(kExecutable) - 1;
  if (length > size) {
    length = size;
  }
  memcpy(buffer, kExecutable, length);
  return static_cast<ssize_t>(length);
}

}  // extern "C"

// Bring-up: the game did not reach the server (28-dic). Every network step, with its error.
namespace {
void net_say(const char* what, int fd, long result, const sockaddr* address) {
  static int lines;
  const int saved = errno;
  if (__atomic_add_fetch(&lines, 1, __ATOMIC_RELAXED) <= 400) {
    char line[160];
    unsigned char ip[4] = {};
    unsigned port = 0, family = 0;
    if (address) {
      const auto* in = reinterpret_cast<const sockaddr_in*>(address);
      memcpy(ip, &in->sin_addr, 4);
      port = ntohs(in->sin_port);
      family = in->sin_family;
    }
    snprintf(line, sizeof(line), "net: %s fd %d -> %ld errno %d af %u %u.%u.%u.%u:%u\n", what, fd,
             result, result < 0 ? saved : 0, family, ip[0], ip[1], ip[2], ip[3], port);
    say(line);
  }
  errno = saved;
}
}  // namespace

extern "C" {
int __real_socket(int, int, int);
int __real_connect(int, const sockaddr*, socklen_t);
int __real_bind(int, const sockaddr*, socklen_t);
ssize_t __real_send(int, const void*, size_t, int);
ssize_t __real_sendto(int, const void*, size_t, int, const sockaddr*, socklen_t);
ssize_t __real_recv(int, void*, size_t, int);
ssize_t __real_recvfrom(int, void*, size_t, int, sockaddr*, socklen_t*);
int __real_getsockopt(int, int, int, void*, socklen_t*);
int __real_setsockopt(int, int, int, const void*, socklen_t);

int __wrap_socket(int family, int type, int protocol) {
  const int result = __real_socket(family, type, protocol);
  char what[48];
  snprintf(what, sizeof(what), "socket(%d,%d,%d)", family, type, protocol);
  net_say(what, result, result, nullptr);
  return result;
}
int __wrap_connect(int fd, const sockaddr* name, socklen_t length) {
  const int result = __real_connect(fd, name, length);
  net_say("connect", fd, result, name);
  return result;
}
int __wrap_bind(int fd, const sockaddr* name, socklen_t length) {
  const int result = __real_bind(fd, name, length);
  net_say("bind", fd, result, name);
  return result;
}
ssize_t __wrap_send(int fd, const void* data, size_t size, int flags) {
  const ssize_t result = __real_send(fd, data, size, flags);
  net_say("send", fd, result, nullptr);
  return result;
}
ssize_t __wrap_sendto(int fd, const void* data, size_t size, int flags, const sockaddr* to,
                      socklen_t length) {
  const ssize_t result = __real_sendto(fd, data, size, flags, to, length);
  net_say("sendto", fd, result, to);
  return result;
}
ssize_t __wrap_recv(int fd, void* data, size_t size, int flags) {
  const ssize_t result = __real_recv(fd, data, size, flags);
  if (result >= 0 || errno != EAGAIN) {
    net_say("recv", fd, result, nullptr);
  }
  return result;
}
ssize_t __wrap_recvfrom(int fd, void* data, size_t size, int flags, sockaddr* from,
                        socklen_t* length) {
  const ssize_t result = __real_recvfrom(fd, data, size, flags, from, length);
  if (result >= 0 || errno != EAGAIN) {
    net_say("recvfrom", fd, result, result >= 0 ? from : nullptr);
  }
  return result;
}
int __wrap_getsockopt(int fd, int level, int name, void* value, socklen_t* length) {
  const int result = __real_getsockopt(fd, level, name, value, length);
  if (result != 0 || (name == SO_ERROR && value && *static_cast<int*>(value))) {
    net_say("getsockopt", fd, result != 0 ? result : *static_cast<int*>(value), nullptr);
  }
  return result;
}
int __wrap_setsockopt(int fd, int level, int name, const void* value, socklen_t length) {
  const int result = __real_setsockopt(fd, level, name, value, length);
  if (result != 0) {
    char what[48];
    snprintf(what, sizeof(what), "setsockopt(%d,%d)", level, name);
    net_say(what, fd, result, nullptr);
  }
  return result;
}
}

// The engine prepares each game socket with a pipe that wakes its waits, and the game's socket was
// closed right after being made (28-dic): say what fails, and stand in for a refused pipe.
extern "C" {
int __real_pipe(int[2]);
int __real_fcntl(int, int, ...);

int __wrap_fcntl(int fd, int command, long argument) {
  const int result = __real_fcntl(fd, command, argument);
  // The console refuses (EACCES) to change a socket's blocking mode this way (28-dic): it has its
  // own socket option for it, with ioctl as the other way.
  // Close-on-exec is refused for a pipe (EINVAL), and the engine gives the socket up over it; no
  // program is ever run from here, so there is nothing for it to do.
  if (result == -1 && command == F_SETFD) {
    return 0;
  }
  if (result == -1 && command == F_SETFL) {
    int on = (argument & O_NONBLOCK) != 0;
    constexpr int kNonBlockingOption = 0x1200;  // SCE_NET_SO_NBIO
    const bool by_option = __real_setsockopt(fd, SOL_SOCKET, kNonBlockingOption, &on, sizeof(on)) == 0;
    if (by_option || ioctl(fd, FIONBIO, &on) == 0) {
      net_say(by_option ? "nonblocking by option" : "nonblocking by ioctl", fd, on, nullptr);
      return 0;
    }
  }
  if (result == -1) {
    char what[48];
    snprintf(what, sizeof(what), "fcntl(%d,0x%lx)", command, argument);
    net_say(what, fd, result, nullptr);
  }
  return result;
}

int __wrap_pipe(int ends[2]) {
  if (__real_pipe(ends) == 0) {
    return 0;
  }
  net_say("pipe", -1, -1, nullptr);
  // Two ends of one local connection do the same job.
  const int listener = __real_socket(AF_INET, SOCK_STREAM, 0);
  sockaddr_in address{};
  address.sin_len = sizeof(address);
  address.sin_family = AF_INET;
  address.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
  socklen_t length = sizeof(address);
  auto* name = reinterpret_cast<sockaddr*>(&address);
  int writer = -1;
  int reader = -1;
  if (listener >= 0 && __real_bind(listener, name, length) == 0 && listen(listener, 1) == 0 &&
      getsockname(listener, name, &length) == 0) {
    writer = __real_socket(AF_INET, SOCK_STREAM, 0);
    if (writer >= 0 && __real_connect(writer, name, length) == 0) {
      reader = accept(listener, nullptr, nullptr);
    }
  }
  if (listener >= 0) {
    close(listener);
  }
  net_say("pipe stand-in", reader, reader, name);
  if (reader < 0) {
    if (writer >= 0) {
      close(writer);
    }
    return -1;
  }
  ends[0] = reader;
  ends[1] = writer;
  return 0;
}
}

// Changing mods restarts the game with another data folder (the engine's execv). The console has
// its own way to restart the app; the folder chosen is kept on the console and read back at start.
extern "C" int __wrap_execv(const char*, char* const argv[]) {
  static const char kRoot[] = "--game_data_root=";
  // The console gives no command line, so the folder may well be the first one.
  for (int i = 0; argv && argv[i]; ++i) {
    if (strncmp(argv[i], kRoot, sizeof(kRoot) - 1) != 0) {
      continue;
    }
    const char* root = argv[i] + sizeof(kRoot) - 1;
    const int file = open("/data/openjam/mod.txt", O_WRONLY | O_CREAT | O_TRUNC, 0666);
    if (file >= 0) {
      (void)!write(file, root, strlen(root));
      close(file);
    }
  }
  fflush(nullptr);
  const int asked = sceSystemServiceLoadExec("/app0/eboot.bin", nullptr);
  char line[64];
  snprintf(line, sizeof(line), "boot: restart asked, 0x%08x\n", static_cast<unsigned>(asked));
  say(line);
  if (asked == 0) {
    for (;;) {
      sleep(1);
    }
  }
  errno = ENOSYS;
  return -1;
}
