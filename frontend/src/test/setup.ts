import "@testing-library/jest-dom";

// Mock ResizeObserver for Recharts in JSDOM
globalThis.ResizeObserver = class ResizeObserver {
  observe() {}
  unobserve() {}
  disconnect() {}
};
