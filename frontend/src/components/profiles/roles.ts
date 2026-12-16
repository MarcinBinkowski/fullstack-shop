import { RoleEnum } from "@/api/generated/shop/schemas/roleEnum";

export const ROLE_LABELS: Record<RoleEnum, string> = {
  [RoleEnum.NUMBER_1]: "Admin",
  [RoleEnum.NUMBER_2]: "Employee",
  [RoleEnum.NUMBER_3]: "User",
};
