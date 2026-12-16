import { createFileRoute, Outlet, useRouter } from "@tanstack/react-router";
import { Loader2 } from "lucide-react";
import { useEffect } from "react";
import DashboardLayout from "@/components/layout/DashboardLayout";
import { useAuthStore } from "@/stores/authStore";

function AuthenticatedWrapper() {
  const status = useAuthStore((state) => state.status);
  const router = useRouter();

  // The address is read once per sign-out. Following it would also see /login itself.
  useEffect(() => {
    const { href, pathname } = router.state.location;
    if (status === "anonymous" && pathname !== "/login") {
      void router.navigate({ to: "/login", search: { redirect: href }, replace: true });
    }
  }, [status, router]);

  if (status !== "admin") {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-blue-600" />
      </div>
    );
  }

  return (
    <DashboardLayout>
      <Outlet />
    </DashboardLayout>
  );
}

export const Route = createFileRoute("/_authenticated")({
  component: AuthenticatedWrapper,
});
