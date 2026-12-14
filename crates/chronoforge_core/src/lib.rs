//! chronoforge_core — optional Rust acceleration skeleton for DUP ChronoForge.
//!
//! Python remains the reference implementation (`chronoforge.accel` falls back).
//! Build with a Rust toolchain + PyO3 when wiring the `python` feature (wave3+).
//! Not PASS / not soak.

#![forbid(unsafe_code)]

/// ABI version advertised to Python when the extension is loaded.
pub const ABI_VERSION: u32 = 1;

/// Deterministic seed mix (FNV-1a style). Python `accel.seed_mix` uses SHA-256
/// until the PyO3 module is wired; parity tests will lock them together then.
pub fn seed_mix(seed: u64, label: &str) -> u64 {
    let mut h: u64 = seed ^ 0x9e3779b97f4a7c15;
    for b in label.as_bytes() {
        h ^= u64::from(*b);
        h = h.wrapping_mul(0x100000001b3);
    }
    h
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn seed_mix_stable() {
        assert_eq!(seed_mix(42, "explore/1"), seed_mix(42, "explore/1"));
        assert_ne!(seed_mix(42, "a"), seed_mix(42, "b"));
    }
}
