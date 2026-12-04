let accessToken: string | null = null; // keep in memory; refresh via httpOnly cookie in production

export const setAccessToken = (t: string | null) => {
  accessToken = t;
};
export const getAccessToken = () => accessToken;
