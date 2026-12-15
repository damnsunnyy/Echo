import { act, render, screen } from "@testing-library/react";
import App from "./App";

let sockets;

beforeEach(() => {
  sockets = [];
  global.WebSocket = jest.fn(function MockWebSocket(url) {
    this.url = url;
    this.close = jest.fn();
    sockets.push(this);
  });
});

afterEach(() => {
  jest.restoreAllMocks();
});

test("renders the local assistant console and connecting state", () => {
  render(<App />);
  expect(screen.getByRole("heading", { name: /your voice/i })).toBeInTheDocument();
  expect(screen.getByText("CONNECTING")).toBeInTheDocument();
  expect(global.WebSocket).toHaveBeenCalledWith("ws://127.0.0.1:8000/ws");
});

test("updates connection and assistant state from WebSocket events", () => {
  render(<App />);
  const socket = sockets[0];
  act(() => socket.onopen());
  expect(screen.getByText("SERVICE CONNECTED")).toBeInTheDocument();
  act(() => socket.onmessage({ data: "Listening for wake word" }));
  expect(screen.getByRole("heading", { name: "Listening" })).toBeInTheDocument();
  expect(screen.getByText("Listening for wake word")).toBeInTheDocument();
  act(() => socket.onmessage({ data: "Error: microphone unavailable" }));
  expect(screen.getByRole("heading", { name: "Needs attention" })).toBeInTheDocument();
});

test("closes the WebSocket when the console unmounts", () => {
  const { unmount } = render(<App />);
  const socket = sockets[0];
  unmount();
  expect(socket.close).toHaveBeenCalledTimes(1);
});
