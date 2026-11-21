/* global AudioWorkletProcessor, sampleRate, registerProcessor */
/* Isolated S-VOICE PCM candidate. Outputs silence; never monitors the mic to speakers. */
class InteractiveCaptureProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.running = true;
    this.frame = new Float32Array(Math.round(sampleRate * 0.02));
    this.used = 0;
    this.port.onmessage = event => {
      if (event.data === "stop") { this.running = false; this.frame.fill(0); this.used = 0; }
    };
  }
  process(inputs) {
    if (!this.running) return false;
    const channels = inputs[0];
    if (!channels?.length) return true;
    for (let index = 0; index < channels[0].length; index++) {
      let value = 0;
      for (const channel of channels) value += channel[index] || 0;
      this.frame[this.used++] = value / channels.length;
      if (this.used === this.frame.length) {
        this.port.postMessage(this.frame, [this.frame.buffer]);
        this.frame = new Float32Array(Math.round(sampleRate * 0.02)); this.used = 0;
      }
    }
    return true;
  }
}
registerProcessor("aven-interactive-capture", InteractiveCaptureProcessor);
