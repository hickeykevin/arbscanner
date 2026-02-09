import axios from "axios";

const API_KEY = process.env.NEXT_PUBLIC_ODDS_IO_API_KEY;
const BASE_URL = "https://api.odds-api.io/v3";

if (!API_KEY) {
    console.warn("Missing NEXT_PUBLIC_ODDS_IO_API_KEY environment variable. Real data will fail.");
}

export const oddsApiClient = axios.create({
    baseURL: BASE_URL,
    headers: {
        "Content-Type": "application/json",
    },
    params: {
        apiKey: API_KEY, // Auth via query param
    },
});

oddsApiClient.interceptors.response.use(
    (response) => response,
    (error) => {
        console.error("Odds-API.io Error:", error.response?.data || error.message);
        return Promise.reject(error);
    }
);
