
export type ReadLine = {
    text: string;
    confidence: number;
    box: number[];
  };
  
  export type ReadResult = {
    lines: ReadLine[];
    seconds: number;
  };
  
  export type AppStatus =
    | "idle"
    | "camera-running"  
    | "image-captured"
    | "recognizing"
    | "complete"
    | "error";