import { shell } from "@/lib/offline";

export function GET() {
  return new Response(shell, {headers: {"Content-Type":"text/html; charset=utf-8",
    "Cache-Control":"no-store", "X-Frame-Options":"DENY"}});
}
