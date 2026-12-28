import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { API_URL } from "@/lib/api";
import NewWorkshop from "./NewWorkshop";

/** Resume the latest workshop before sending any workshop entry UI. */
export default async function CommunicateHome() {
  const jar = await cookies();
  const session = jar.get("__Host-sv")?.value ?? jar.get("sv_dev")?.value;
  // With a separate API hostname, only the browser can send that host's cookie.
  if (!session) return <NewWorkshop />;
  if (!/^[\w-]{43}$/.test(session)) redirect("/login");

  const response = await fetch(new URL("/api/v1/sessions", API_URL), {
    headers: { Authorization: `Bearer ${session}` },
    cache: "no-store",
    redirect: "error",
    signal: AbortSignal.timeout(5000),
  }).catch(() => null);

  if (response?.status === 401) redirect("/login?expired=1");
  const sessions: unknown = response?.ok ? await response.json().catch(() => null) : null;

  if (Array.isArray(sessions)) {
    if (sessions.length === 0) return <NewWorkshop />;
    const id = sessions[0]?.id;
    if (Number.isSafeInteger(id) && id > 0) redirect(`/communicate/${id}`);
  }

  return (
    <div className="shell stack">
      <h1>Could not open your workshop</h1>
      <p role="alert">The server could not load your sessions. Try again in a moment.</p>
      <a href="/communicate">Try again</a>
      <a href="/write">Write offline</a>
    </div>
  );
}
