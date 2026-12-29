// std::atomic_ref for the PS5 SDK's libc++ 18, which does not have it yet (libc++ 19 does).
// Only what the engine uses, on top of the compiler's __atomic builtins. Force-included.
#pragma once
#if defined(__cplusplus) && __cplusplus >= 202002L
#include <atomic>
#include <cstddef>
#include <type_traits>
#include <sys/mman.h>

// Also here: FreeBSD's mincore takes char*, the port passes Linux's unsigned char*.
inline int mincore(const void* address, std::size_t length, unsigned char* vector) {
  return ::mincore(address, length, reinterpret_cast<char*>(vector));
}

#if !defined(__cpp_lib_atomic_ref)
namespace std {

template <class T>
struct atomic_ref {
  static_assert(is_trivially_copyable_v<T>);
  using value_type = T;
  static constexpr size_t required_alignment = sizeof(T) > alignof(T) ? sizeof(T) : alignof(T);
  static constexpr bool is_always_lock_free = __atomic_always_lock_free(sizeof(T), nullptr);

  explicit atomic_ref(T& object) noexcept : ptr_(__builtin_addressof(object)) {}
  atomic_ref(const atomic_ref&) noexcept = default;
  atomic_ref& operator=(const atomic_ref&) = delete;

  T load(memory_order order = memory_order_seq_cst) const noexcept {
    alignas(T) unsigned char storage[sizeof(T)];
    T* out = reinterpret_cast<T*>(storage);
    __atomic_load(ptr_, out, static_cast<int>(order));
    return *out;
  }
  void store(T value, memory_order order = memory_order_seq_cst) const noexcept {
    __atomic_store(ptr_, &value, static_cast<int>(order));
  }
  T exchange(T value, memory_order order = memory_order_seq_cst) const noexcept {
    alignas(T) unsigned char storage[sizeof(T)];
    T* out = reinterpret_cast<T*>(storage);
    __atomic_exchange(ptr_, &value, out, static_cast<int>(order));
    return *out;
  }
  bool compare_exchange_weak(T& expected, T desired, memory_order success,
                             memory_order failure) const noexcept {
    return __atomic_compare_exchange(ptr_, &expected, &desired, true, static_cast<int>(success),
                                     static_cast<int>(failure));
  }
  bool compare_exchange_strong(T& expected, T desired, memory_order success,
                               memory_order failure) const noexcept {
    return __atomic_compare_exchange(ptr_, &expected, &desired, false, static_cast<int>(success),
                                     static_cast<int>(failure));
  }
  bool compare_exchange_weak(T& expected, T desired,
                             memory_order order = memory_order_seq_cst) const noexcept {
    return compare_exchange_weak(expected, desired, order, failure_order(order));
  }
  bool compare_exchange_strong(T& expected, T desired,
                               memory_order order = memory_order_seq_cst) const noexcept {
    return compare_exchange_strong(expected, desired, order, failure_order(order));
  }
  T fetch_add(T value, memory_order order = memory_order_seq_cst) const noexcept
    requires is_integral_v<T>
  {
    return __atomic_fetch_add(ptr_, value, static_cast<int>(order));
  }
  T fetch_sub(T value, memory_order order = memory_order_seq_cst) const noexcept
    requires is_integral_v<T>
  {
    return __atomic_fetch_sub(ptr_, value, static_cast<int>(order));
  }
  T fetch_or(T value, memory_order order = memory_order_seq_cst) const noexcept
    requires is_integral_v<T>
  {
    return __atomic_fetch_or(ptr_, value, static_cast<int>(order));
  }
  T fetch_and(T value, memory_order order = memory_order_seq_cst) const noexcept
    requires is_integral_v<T>
  {
    return __atomic_fetch_and(ptr_, value, static_cast<int>(order));
  }
  T operator=(T value) const noexcept {
    store(value);
    return value;
  }
  operator T() const noexcept { return load(); }

 private:
  static constexpr memory_order failure_order(memory_order order) {
    return order == memory_order_acq_rel   ? memory_order_acquire
           : order == memory_order_release ? memory_order_relaxed
                                           : order;
  }
  T* ptr_;
};

template <class T>
atomic_ref(T&) -> atomic_ref<T>;

}  // namespace std
#endif
#endif
