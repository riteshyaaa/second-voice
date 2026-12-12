class StreamProcessor extends AudioWorkletProcessor {
  process(inputs) {
    const channels = inputs[0];
    if (channels && channels.length) {
      const mono = new Float32Array(channels[0].length);
      for (let c = 0; c < channels.length; c++) {
        const input = channels[c];
        for (let i = 0; i < mono.length; i++) mono[i] += input[i] / channels.length;
      }
      this.port.postMessage(mono, [mono.buffer]);
    }
    return true;
  }
}
registerProcessor("secondvoice-stream", StreamProcessor);
