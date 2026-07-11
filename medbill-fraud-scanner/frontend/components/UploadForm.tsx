"use client";

import { useRouter } from "next/navigation";
import { useRef, useState } from "react";
import { analyzeDocument, uploadDocument } from "@/lib/api";

const ACCEPTED_TYPES = ["application/pdf", "image/png", "image/jpeg"];

export default function UploadForm() {
  const router = useRouter();
  const inputRef = useRef<HTMLInputElement>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [status, setStatus] = useState<"idle" | "uploading" | "analyzing" | "error">("idle");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  async function handleFile(file: File) {
    if (!ACCEPTED_TYPES.includes(file.type)) {
      setStatus("error");
      setErrorMessage("Please upload a PDF, PNG, or JPG file.");
      return;
    }
    setErrorMessage(null);
    try {
      setStatus("uploading");
      const upload = await uploadDocument(file);
      setStatus("analyzing");
      await analyzeDocument(upload.document_id);
      router.push(`/results/${upload.document_id}`);
    } catch (err) {
      setStatus("error");
      setErrorMessage(err instanceof Error ? err.message : "Something went wrong.");
    }
  }

  function onDrop(e: React.DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file) handleFile(file);
  }

  const isBusy = status === "uploading" || status === "analyzing";

  return (
    <div className="max-w-2xl mx-auto">
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={onDrop}
        onClick={() => !isBusy && inputRef.current?.click()}
        className={`cursor-pointer rounded-2xl border-2 border-dashed p-12 text-center transition-colors ${
          isDragging ? "border-emerald-500 bg-emerald-50" : "border-gray-300 bg-white"
        } ${isBusy ? "opacity-60 pointer-events-none" : ""}`}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,.png,.jpg,.jpeg"
          className="hidden"
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) handleFile(file);
          }}
        />
        <p className="text-lg font-medium text-gray-900">
          {isBusy ? "Working on it…" : "Drop your itemized bill here"}
        </p>
        <p className="text-sm text-gray-500 mt-1">
          {status === "uploading" && "Scanning your document..."}
          {status === "analyzing" && "Analyzing charges against reference pricing..."}
          {status === "idle" && "PDF, PNG, or JPG — or click to browse"}
        </p>
      </div>
      {errorMessage && (
        <p className="mt-4 text-sm text-red-700 bg-red-50 border border-red-200 rounded-lg px-4 py-2">
          {errorMessage}
        </p>
      )}
    </div>
  );
}
