//! Modbus RTU の読み取り専用スレーブの中核（no_std、依存なし。S008、ADR-0002）。
//!
//! 配置は `src/Python/controls/modbus_loopback.py`（Modbus TCP の loopback）と同じ。
//! 保持レジスタ 0 番に温度の 10 倍を符号付き 16 ビットで置く（215 = 21.5 ℃）。
//! 応えるのは FC03 の 0 番 1 語だけ。FC03 の他の番地は例外 02、他の機能（書き込みを含む）は例外 01。
//! 書き込みの機能は作らない（実設備への書き込みは禁止）。
//!
//! ESP32 では UART（RS-485 の送受信器）から 1 枠を受け取ったら [`respond`] を呼び、返った長さだけ送る。
//! その配線（esp-hal）はこのクレートに入れていない。
#![cfg_attr(not(test), no_std)]

/// 応答の最大の長さ（unit, fc, 2, hi, lo, crc lo, crc hi）。
pub const MAX_RESPONSE: usize = 7;

/// Modbus の CRC-16（多項式 0xA001 の反転、初期値 0xFFFF）。
pub fn crc16(data: &[u8]) -> u16 {
    let mut crc = 0xFFFFu16;
    for &byte in data {
        crc ^= u16::from(byte);
        for _ in 0..8 {
            crc = if crc & 1 != 0 { (crc >> 1) ^ 0xA001 } else { crc >> 1 };
        }
    }
    crc
}

/// 温度 [℃] を 0.1 ℃ 刻みのレジスタ値にする。範囲外と NaN は None。
pub fn encode_temperature(celsius: f32) -> Option<u16> {
    let tenths = celsius * 10.0;
    if !(-3276.8..=3276.7).contains(&celsius) || tenths.is_nan() {
        return None;
    }
    // no_std では f32::round が無い。0 から遠ざける四捨五入（round と同じ）を手で書く。`as` は 0 に向けて切り捨てる
    let rounded = if tenths >= 0.0 { tenths + 0.5 } else { tenths - 0.5 };
    Some(rounded as i16 as u16)
}

/// 1 枠の要求に対する応答を `out` に書き、その長さを返す。
/// 自分宛てでない枠、CRC の合わない枠、長さの違う枠には応えない（None）。RTU では黙るのが決まり。
pub fn respond(unit: u8, register0: u16, request: &[u8], out: &mut [u8; MAX_RESPONSE]) -> Option<usize> {
    if request.len() < 4 || request[0] != unit {
        return None;
    }
    let (body, tail) = request.split_at(request.len() - 2);
    if crc16(body) != u16::from_le_bytes([tail[0], tail[1]]) {
        return None;
    }
    let function = body[1];
    let len = match (function, body.len()) {
        (3, 6) => {
            let address = u16::from_be_bytes([body[2], body[3]]);
            let count = u16::from_be_bytes([body[4], body[5]]);
            if address == 0 && count == 1 {
                let [hi, lo] = register0.to_be_bytes();
                out[..5].copy_from_slice(&[unit, 3, 2, hi, lo]);
                5
            } else {
                out[..3].copy_from_slice(&[unit, 0x83, 2]);
                3
            }
        }
        (3, _) => return None,
        _ => {
            out[..3].copy_from_slice(&[unit, function | 0x80, 1]);
            3
        }
    };
    let crc = crc16(&out[..len]).to_le_bytes();
    out[len..len + 2].copy_from_slice(&crc);
    Some(len + 2)
}

#[cfg(test)]
mod tests {
    use super::*;

    // 期待値は Python の独立した CRC の実装で作った（S008 の作業記録）。要求の枠は Modbus の資料でよく使われる値と同じ
    const REQ: [u8; 8] = [0x01, 0x03, 0x00, 0x00, 0x00, 0x01, 0x84, 0x0A];

    fn call(register0: u16, request: &[u8]) -> Option<Vec<u8>> {
        let mut out = [0u8; MAX_RESPONSE];
        respond(1, register0, request, &mut out).map(|n| out[..n].to_vec())
    }

    #[test]
    fn crc_of_known_request() {
        assert_eq!(crc16(&REQ[..6]), 0x0A84);
    }

    #[test]
    fn reads_register_zero() {
        assert_eq!(call(215, &REQ).unwrap(), [0x01, 0x03, 0x02, 0x00, 0xD7, 0xF8, 0x1A]);
    }

    #[test]
    fn negative_temperature_round_trips() {
        let word = encode_temperature(-10.0).unwrap();
        assert_eq!(word, 0xFF9C);
        assert_eq!(call(word, &REQ).unwrap(), [0x01, 0x03, 0x02, 0xFF, 0x9C, 0xF9, 0xDD]);
    }

    #[test]
    fn other_address_is_exception_02() {
        assert_eq!(call(215, &[0x01, 0x03, 0x00, 0x01, 0x00, 0x01, 0xD5, 0xCA]).unwrap(), [0x01, 0x83, 0x02, 0xC0, 0xF1]);
    }

    #[test]
    fn write_is_refused_with_exception_01() {
        assert_eq!(call(215, &[0x01, 0x06, 0x00, 0x00, 0x00, 0x01, 0x48, 0x0A]).unwrap(), [0x01, 0x86, 0x01, 0x83, 0xA0]);
    }

    #[test]
    fn silent_on_bad_crc_other_unit_or_short_frame() {
        let mut bad = REQ;
        bad[7] ^= 1;
        assert_eq!(call(215, &bad), None);
        let mut other = REQ;
        other[0] = 2;
        assert_eq!(call(215, &other), None);
        assert_eq!(call(215, &REQ[..3]), None);
        assert_eq!(call(215, &[]), None);
    }

    #[test]
    fn temperature_encoding_limits() {
        assert_eq!(encode_temperature(21.5), Some(215));
        assert_eq!(encode_temperature(-0.25), Some((-3i16) as u16));
        assert_eq!(encode_temperature(0.04), Some(0));
        assert_eq!(encode_temperature(f32::NAN), None);
        assert_eq!(encode_temperature(4000.0), None);
    }
}
