import type { AxiosRequestConfig } from "axios";
import { request } from "./client";

export type { BodyType, ErrorType } from "./client";

export const authInstance = <T>(config: AxiosRequestConfig): Promise<T> =>
  request<T>(config);
