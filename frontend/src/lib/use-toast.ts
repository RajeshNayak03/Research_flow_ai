"use client";
import { useCallback, useRef, useState } from "react";

export function useToast(): [string, (m: string) => void] {
  const [msg, setMsg] = useState("");
  const t = useRef<ReturnType<typeof setTimeout>>(undefined);
  const show = useCallback((m: string) => {
    setMsg(m);
    clearTimeout(t.current);
    t.current = setTimeout(() => setMsg(""), 2600);
  }, []);
  return [msg, show];
}
