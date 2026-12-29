// The PS5 (FreeBSD) machine context, read the way the engine reads Linux's: as an array of
// registers indexed by REG_*. Needs the PS5 fork of the payload SDK, whose ucontext_t has
// uc_mcontext where the console puts it.
#pragma once
#include <ps5platform/context.h>
#include <ucontext.h>

#include <cstddef>
#include <cstdint>

#define REX_PS5_REG(field) (static_cast<int>(offsetof(mcontext_t, field) / sizeof(long)))
#define REG_RAX REX_PS5_REG(mc_rax)
#define REG_RCX REX_PS5_REG(mc_rcx)
#define REG_RDX REX_PS5_REG(mc_rdx)
#define REG_RBX REX_PS5_REG(mc_rbx)
#define REG_RSP REX_PS5_REG(mc_rsp)
#define REG_RBP REX_PS5_REG(mc_rbp)
#define REG_RSI REX_PS5_REG(mc_rsi)
#define REG_RDI REX_PS5_REG(mc_rdi)
#define REG_R8 REX_PS5_REG(mc_r8)
#define REG_R9 REX_PS5_REG(mc_r9)
#define REG_R10 REX_PS5_REG(mc_r10)
#define REG_R11 REX_PS5_REG(mc_r11)
#define REG_R12 REX_PS5_REG(mc_r12)
#define REG_R13 REX_PS5_REG(mc_r13)
#define REG_R14 REX_PS5_REG(mc_r14)
#define REG_R15 REX_PS5_REG(mc_r15)
#define REG_RIP REX_PS5_REG(mc_rip)
#define REG_EFL REX_PS5_REG(mc_rflags)
#define REG_ERR REX_PS5_REG(mc_err)

using greg_t = long;
using rex_ps5_xmm = std::uint32_t[4];

#define REX_GREGS(mc) (reinterpret_cast<greg_t*>(&const_cast<mcontext_t&>(mc)))
// The XMM registers start 160 bytes into the FXSAVE area that mc_fpstate holds.
#define REX_XMM(mc) \
  (reinterpret_cast<rex_ps5_xmm*>(reinterpret_cast<char*>(const_cast<mcontext_t&>(mc).mc_fpstate) + 160))
