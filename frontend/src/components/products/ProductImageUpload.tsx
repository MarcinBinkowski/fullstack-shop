import { useState, useCallback, useEffect, useRef } from "react";
import { keepPreviousData } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  useCatalogImagesList,
  useCatalogImagesCreate,
  useCatalogImagesDestroy,
  useCatalogImagesSetPrimaryCreate,
} from "@/api/generated/shop/catalog/catalog";
import { RecordLoadError, RecordLoading } from "@/components/common/RecordState";
import { toast } from "sonner";
import { ChevronLeft, ChevronRight, Upload, X, Star, Image } from "lucide-react";

const PAGE_SIZE = 12;
const IMAGE_TYPES = ["image/jpeg", "image/png", "image/webp"];

interface ProductImageUploadProps {
  productId: number;
  disabled?: boolean;
}

export function ProductImageUpload({
  productId,
  disabled,
}: ProductImageUploadProps) {
  const [dragActive, setDragActive] = useState(false);
  const [page, setPage] = useState(1);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const { data, isLoading, refetch } = useCatalogImagesList(
    { product: productId, page, page_size: PAGE_SIZE },
    { query: { placeholderData: keepPreviousData } },
  );
  const images = data?.results ?? [];
  const pageCount = data ? Math.max(1, Math.ceil(data.count / PAGE_SIZE)) : 1;

  useEffect(() => {
    if (page > pageCount) setPage(pageCount);
  }, [page, pageCount]);
  const createMutation = useCatalogImagesCreate();
  const deleteMutation = useCatalogImagesDestroy();
  const setPrimaryMutation = useCatalogImagesSetPrimaryCreate();

  const uploadFiles = useCallback(
    async (files: File[]) => {
      if (!files.length) return;

      const MAX_MB = 10;
      const accepted = files.filter((f) => {
        const okType = IMAGE_TYPES.includes(f.type);
        const okSize = f.size <= MAX_MB * 1024 * 1024;
        if (!okType) toast.error(`${f.name}: use a JPEG, PNG or WebP image`);
        if (!okSize) toast.error(`${f.name}: over ${MAX_MB}MB`);
        return okType && okSize;
      });

      try {
        for (const file of accepted) {
          await createMutation.mutateAsync({
            data: { image: file, product: productId },
          });
          toast.success(`Uploaded ${file.name}`);
        }
      } catch {
        // The API client already showed the failure; stop the remaining uploads.
      } finally {
        void refetch();
      }
    },
    [createMutation, productId, refetch],
  );

  const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    const files = event.target.files;
    if (files?.length) {
      void uploadFiles(Array.from(files));
      event.currentTarget.value = "";
    }
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setDragActive(true);
  };

  const handleDragLeave = (e: React.DragEvent) => {
    e.preventDefault();
    setDragActive(false);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragActive(false);
    if (!isDisabled) void uploadFiles(Array.from(e.dataTransfer.files));
  };

  const handleDelete = (imageId: number) => {
    deleteMutation.mutate(
      { id: imageId },
      {
        onSuccess: () => {
          toast.success("Image deleted");
          void refetch();
        },
      },
    );
  };

  const handleSetPrimary = (imageId: number) => {
    setPrimaryMutation.mutate(
      { id: imageId },
      {
        onSuccess: () => {
          toast.success("Primary image updated");
          void refetch();
        },
      },
    );
  };

  const busy =
    createMutation.isPending ||
    deleteMutation.isPending ||
    setPrimaryMutation.isPending;

  const isDisabled = disabled || busy;

  return (
    <div className="space-y-4">
      <Card>
        <CardContent className="p-6">
          <div
            onClick={() => fileInputRef.current?.click()}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
            className={`border-2 border-dashed rounded-md flex flex-col items-center justify-center py-8 px-4 text-center cursor-pointer transition-colors ${
              dragActive
                ? "border-blue-400 bg-blue-50"
                : "border-gray-300 hover:border-gray-400"
            } ${isDisabled ? "opacity-50 cursor-not-allowed" : ""}`}
          >
            <input
              ref={fileInputRef}
              type="file"
              multiple
              accept={IMAGE_TYPES.join(",")}
              onChange={handleFileSelect}
              onClick={(event) => event.stopPropagation()}
              className="sr-only"
              id="image-upload"
              disabled={isDisabled}
            />
            <Upload
              className="mx-auto mb-2 text-gray-400"
              width="40"
              height="40"
            />
            <p className="text-sm text-gray-600 mb-1">
              {dragActive
                ? "Drop images here..."
                : "Drag & drop images here, or click to select"}
            </p>
            <p className="text-xs text-gray-500">
              JPEG, PNG or WebP up to 10 MB each
            </p>
            <Button
              type="button"
              variant="outline"
              className="mt-2"
              disabled={isDisabled}
            >
              Select Images
            </Button>
          </div>
        </CardContent>
      </Card>

      {isLoading && <RecordLoading label="images" />}
      {!isLoading && !data && <RecordLoadError label="images" onRetry={refetch} />}

      {images.length > 0 && (
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
          {images.map((image) => (
            <Card key={image.id} className="relative group">
              <CardContent className="p-2">
                <div className="relative aspect-square">
                  <img
                    src={image.image_url || undefined}
                    alt="Product image"
                    className="w-full h-full object-cover rounded"
                  />

                  {image.is_primary && (
                    <div className="absolute top-1 left-1 bg-yellow-500 text-white px-1 py-0.5 rounded text-xs">
                      Primary
                    </div>
                  )}

                  <div className="absolute top-1 right-1 flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                    {!image.is_primary && (
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        onClick={() => handleSetPrimary(image.id)}
                        className="h-6 w-6 p-0"
                        disabled={isDisabled}
                        aria-label="Make primary image"
                      >
                        <Star className="h-3 w-3" />
                      </Button>
                    )}
                    <Button
                      type="button"
                      size="sm"
                      variant="destructive"
                      onClick={() => handleDelete(image.id)}
                      className="h-6 w-6 p-0"
                      disabled={isDisabled}
                      aria-label="Delete image"
                    >
                      <X className="h-3 w-3" />
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {pageCount > 1 && (
        <div className="flex items-center justify-between">
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => setPage((current) => current - 1)}
            disabled={page <= 1}
          >
            <ChevronLeft className="h-4 w-4" />
            Previous
          </Button>
          <span className="text-sm text-muted-foreground">
            Page {page} of {pageCount}
          </span>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => setPage((current) => current + 1)}
            disabled={page >= pageCount}
          >
            Next
            <ChevronRight className="h-4 w-4" />
          </Button>
        </div>
      )}

      {data?.count === 0 && (
        <Card>
          <CardContent className="p-6">
            <div className="text-center text-muted-foreground">
              <Image className="mx-auto mb-2" width="40" height="40" />
              <p>No images uploaded yet</p>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
