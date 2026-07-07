export function cleanParams(params) {
  const result = {};

  Object.keys(params).forEach((key) => {
    const value = params[key];

    if (value !== "" && value !== null && value !== undefined) {
      result[key] = value;
    }
  });

  return result;
}
