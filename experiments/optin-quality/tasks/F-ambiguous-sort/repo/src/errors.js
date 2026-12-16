// Errors caused by the caller's input. The handler turns these into 400 responses; anything else is a 500.
export class BadRequestError extends Error {
  constructor(message) {
    super(message);
    this.name = "BadRequestError";
  }
}
