import { useMemo } from "react";
import { createFileRoute, useNavigate } from "@tanstack/react-router";
import type { MRT_ColumnDef } from "material-react-table";
import {
  useProfileProfilesList,
  useProfileProfilesDestroy,
} from "@/api/generated/shop/profile/profile";
import type { ProfileList } from "@/api/generated/shop/schemas";
import { CrudListPage } from "@/components/common/listPages";
import {
  createDateColumn,
  createBooleanColumn,
} from "@/components/common/listPageHelpers/columnHelpers";
import { ROLE_LABELS } from "@/components/profiles/roles";

function ProfilesPage() {
  const navigate = useNavigate();
  const deleteMutation = useProfileProfilesDestroy();

  const columns = useMemo<MRT_ColumnDef<ProfileList>[]>(
    () => [
      { accessorKey: "id", header: "ID" },
      {
        accessorKey: "user__email",
        header: "Email",
        Cell: ({ row }) => row.original.user_email || "-",
      },
      { accessorKey: "first_name", header: "First Name" },
      { accessorKey: "last_name", header: "Last Name" },
      {
        accessorKey: "role",
        header: "Role",
        Cell: ({ row }) => ROLE_LABELS[row.original.role],
        enableColumnFilter: true,
        filterVariant: "select",
        filterSelectOptions: Object.entries(ROLE_LABELS).map(
          ([value, label]) => ({ value, label }),
        ),
      },
      createBooleanColumn("profile_completed", "Completed"),
      createDateColumn("created_at", "Created"),
      createDateColumn("updated_at", "Updated"),
    ],
    [],
  );

  const handleDelete = async (row: ProfileList) => {
    if (!confirm(`Delete the account of "${row.display_name}"?`)) return false;
    await deleteMutation.mutateAsync({ id: row.id });
    return true;
  };

  return (
    <CrudListPage
      title="Profiles"
      columns={columns}
      useData={useProfileProfilesList}
      onEdit={(row) => navigate({ to: `/profiles/${row.id}/edit` })}
      onDelete={handleDelete}
    />
  );
}

export const Route = createFileRoute("/_authenticated/profiles/")({
  component: ProfilesPage,
});
