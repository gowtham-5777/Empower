export class ProofError extends Error {}

async function compress(file) {
  const image = new Image();
  const url = URL.createObjectURL(file);
  try {
    image.src = url;
    await image.decode();
    const canvas = document.createElement("canvas");
    const scale = Math.min(
      1,
      1600 / Math.max(image.naturalWidth, image.naturalHeight),
    );
    canvas.width = Math.round(image.naturalWidth * scale);
    canvas.height = Math.round(image.naturalHeight * scale);
    const context = canvas.getContext("2d");
    context.fillStyle = "white";
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.drawImage(image, 0, 0, canvas.width, canvas.height);
    for (const quality of [0.9, 0.8, 0.7, 0.55, 0.4]) {
      const blob = await new Promise((resolve) =>
        canvas.toBlob(resolve, "image/jpeg", quality),
      );
      if (blob && blob.size < 1_200_000)
        return new File([blob], "proof.jpg", { type: blob.type });
    }
  } catch {
    throw new ProofError("We couldn't read that image. Try another photo.");
  } finally {
    URL.revokeObjectURL(url);
  }
  throw new ProofError("Please choose a smaller, clear photo of your proof.");
}

export async function prepareProof(data) {
  const limit = 3_500_000;
  const message =
    "The entire upload must fit within 3.5 MB. Try a smaller PDF or remove the optional selfie.";
  for (const field of ["document_file", "selfie_file"]) {
    const file = data.get(field);
    if (!file) continue;
    if (
      file.size > 1_000_000 &&
      ["image/jpeg", "image/png", "image/webp"].includes(file.type)
    )
      data.set(field, await compress(file));
    else if (file.size > limit) throw new ProofError(message);
  }
  // Include multipart boundaries, filenames and text fields in the budget.
  const body = await new Response(data).blob();
  if (body.size > limit) throw new ProofError(message);
  // Let the browser generate the matching Content-Type boundary on upload.
  return data;
}
