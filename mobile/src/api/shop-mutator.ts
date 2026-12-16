import type { AxiosError, AxiosRequestConfig } from "axios";

import { send } from "@/api/client";

export const shopInstance = <T>(config: AxiosRequestConfig): Promise<T> =>
  send<T>(config);

export type ErrorType<Error> = AxiosError<Error>;
export type BodyType<BodyData> = BodyData;
