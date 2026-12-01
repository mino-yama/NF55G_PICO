#ifndef QR_ERROR_DETAIL_H
#define QR_ERROR_DETAIL_H
#include <string.h>
#include "qr_alt_decoder.h"

// kind13の先頭理由は維持。異常直前の状態と当該HIDだけを固定20バイトで記録する。
// valueは十進Alt入力の蓄積値。桁数超過時は6桁目を加算する前の値である。
static inline void qr_error_detail_pack(uint8_t out[20], qr_alt_error_t reason,
 const qr_alt_decoder_t *before, const uint8_t *report, uint16_t size) {
 memset(out,0,20);
 out[0]=(uint8_t)reason; out[1]=1;
 out[2]=before->length; out[3]=before->digits;
 for(unsigned i=0;i<4;i++) out[4+i]=(uint8_t)(before->value>>(8*i));
 out[8]=before->previous_modifier; out[9]=before->previous_key;
 out[10]=(uint8_t)size; out[11]=(uint8_t)(size>>8);
 if(report) memcpy(out+12,report,size<8?size:8);
}
#endif
