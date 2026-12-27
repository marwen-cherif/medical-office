import { useState } from 'react';
import { toast } from 'sonner';
import { FolderOpen, Loader2, Save } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { humanizeError } from '@/lib/errors';
import { useDocumentsDir, useSetDocumentsDir } from '@/hooks/queries';

export function DocumentsDirCard() {
  const current = useDocumentsDir();
  const save = useSetDocumentsDir();
  const [edited, setEdited] = useState<string | null>(null);

  const data = current.data;
  const path = edited ?? (data?.is_custom ? data.path : '');

  function onSave() {
    save.mutate(path, {
      onSuccess: (saved) => {
        setEdited(null);
        if (saved.template_count > 0) {
          toast.success(`Dossier enregistré : ${saved.template_count} modèle(s) trouvé(s).`);
        } else {
          toast.warning("Dossier enregistré, mais aucun modèle n'y a été trouvé.");
        }
      },
      onError: (e) => toast.error(humanizeError(e)),
    });
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <FolderOpen className="size-4" /> Dossier des documents
        </CardTitle>
        <CardDescription>
          Emplacement des dossiers output, templates et exports, par exemple sur Google Drive.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {current.isLoading && <p className="text-sm text-muted">Chargement…</p>}
        {current.isError && <p className="text-sm text-red">{humanizeError(current.error)}</p>}

        <div className="space-y-2">
          <Label htmlFor="documents-dir">Chemin du dossier</Label>
          <Input
            id="documents-dir"
            aria-describedby="documents-dir-help"
            value={path}
            onChange={(e) => setEdited(e.target.value)}
            placeholder={data && !data.is_custom ? data.path : "Dossier de l'application"}
          />
          {data && !data.available && (
            <p className="text-sm text-red">
              Dossier inaccessible. Vérifiez que Google Drive ou le disque est disponible.
            </p>
          )}
          {data?.available && (
            <p className="text-sm text-muted">{data.template_count} modèle(s) dans ce dossier.</p>
          )}
          <p id="documents-dir-help" className="text-sm text-muted">
            {
              "Aucun fichier n'est déplacé : le dossier doit déjà contenir vos modèles et documents. Laissez vide pour utiliser le dossier de l'application. La base de données reste sur ce PC ; à chaque ouverture, une copie de sauvegarde est ajoutée dans le sous-dossier sauvegardes du dossier choisi."
            }
          </p>
        </div>

        <Button onClick={onSave} disabled={edited === null || save.isPending}>
          {save.isPending ? (
            <Loader2 className="size-4 animate-spin" />
          ) : (
            <Save className="size-4" />
          )}
          Enregistrer
        </Button>
      </CardContent>
    </Card>
  );
}
