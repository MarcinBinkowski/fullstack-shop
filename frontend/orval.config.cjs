module.exports = {
  "allauth-headless": {
    input: {
      target: "../shared/openapi/allauth_openapi.json",
    },
    output: {
      mode: "tags-split",
      target: "./src/api/generated/auth",
      schemas: "./src/api/generated/auth/schemas",
      client: "react-query",
      httpClient: "axios",
      mock: false,
      override: {
        mutator: {
          path: "./src/api/auth-mutator.ts",
          name: "authInstance",
        },
      },
    },
  },

  "allauth-headless-zod": {
    input: {
      target: "../shared/openapi/allauth_openapi.json",
    },
    output: {
      mode: "tags-split",
      target: "./src/api/generated/auth",
      fileExtension: ".zod.ts",
      client: "zod",
      mock: false,
      override: {
        zod: {
          generate: {
            body:     true,
            param:    true,
            query:    true,
            response: true,
          },
          coerce: {
            param: true,
            query: true,
          },
        },
      },
    },
  },
   "shop-django": {
    input: {
      target: "../shared/openapi/shop_openapi.json",
    },
    output: {
      mode: "tags-split",
      target: "./src/api/generated/shop",
      schemas: "./src/api/generated/shop/schemas",
      client: "react-query",
      httpClient: "axios",
      mock: false,
      override: {
        mutator: {
          path: "./src/api/shop-mutator.ts",
          name: "shopInstance",
        },
      },
    },
  },

  "shop-django-zod": {
    input: {
      target: "../shared/openapi/shop_openapi.json",
    },
    output: {
      mode: "tags-split",
      target: "./src/api/generated/shop",
      fileExtension: ".zod.ts",
      client: "zod",
      mock: false,
      override: {
        zod: {
          generate: {
            body: true,
            param: true,
            query: true,
            response: true,
          },
          coerce: {
            param: true,
            query: true,
          },
        },
      },
    },
  },
};
