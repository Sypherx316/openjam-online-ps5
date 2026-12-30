// Fiber switching for the PS5, whose makecontext/swapcontext answer EINVAL (probe, 28 Dec).
// x86-64 System V: a switch keeps the callee-saved registers, MXCSR and the x87 control word on
// the stack being left, and swaps stack pointers. Signal masks are not touched.
#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>

struct ps5_fiber_context {
  void* sp = nullptr;
};

extern "C" void ps5_fiber_switch(void** save_sp, void* load_sp);
__asm__(
    ".text\n"
    ".weak ps5_fiber_switch\n"
    ".type ps5_fiber_switch,@function\n"
    ".p2align 4\n"
    "ps5_fiber_switch:\n"
    "  pushq %rbp\n  pushq %rbx\n  pushq %r12\n  pushq %r13\n  pushq %r14\n  pushq %r15\n"
    "  subq $8, %rsp\n"
    "  stmxcsr (%rsp)\n  fnstcw 4(%rsp)\n"
    "  movq %rsp, (%rdi)\n"
    "  movq %rsi, %rsp\n"
    "  ldmxcsr (%rsp)\n  fldcw 4(%rsp)\n"
    "  addq $8, %rsp\n"
    "  popq %r15\n  popq %r14\n  popq %r13\n  popq %r12\n  popq %rbx\n  popq %rbp\n"
    "  retq\n"
    ".size ps5_fiber_switch, .-ps5_fiber_switch\n");

// Prepares a stack so that the first switch to the context calls entry, which must never return.
inline void ps5_fiber_make(ps5_fiber_context& context, void* stack, std::size_t size,
                           void (*entry)()) {
  auto top = (reinterpret_cast<std::uintptr_t>(stack) + size) & ~std::uintptr_t{15};
  auto* slot = reinterpret_cast<std::uint64_t*>(top);
  *--slot = 0;  // return address of entry: the end of the chain for the unwinder
  *--slot = reinterpret_cast<std::uint64_t>(entry);
  for (int i = 0; i < 6; ++i) *--slot = 0;
  std::uint32_t mxcsr = 0;
  std::uint16_t fcw = 0;
  __asm__ volatile("stmxcsr %0\n fnstcw %1" : "=m"(mxcsr), "=m"(fcw));
  *--slot = 0;
  std::memcpy(slot, &mxcsr, sizeof(mxcsr));
  std::memcpy(reinterpret_cast<char*>(slot) + 4, &fcw, sizeof(fcw));
  context.sp = slot;
}

inline void ps5_fiber_swap(ps5_fiber_context& from, const ps5_fiber_context& to) {
  ps5_fiber_switch(&from.sp, to.sp);
}
