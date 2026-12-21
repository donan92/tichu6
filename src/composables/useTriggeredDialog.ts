import { onBeforeUnmount, ref, type TemplateRef } from 'vue';

export function useTriggeredDialog(
  trigger: TemplateRef<HTMLButtonElement>,
  dialog: TemplateRef<HTMLDialogElement>,
  { focusBeforeOpen = false } = {},
) {
  const opened = ref(false);
  const focusTrigger = () => trigger.value?.focus({ preventScroll: true });

  function open() {
    if (focusBeforeOpen) focusTrigger();
    dialog.value?.showModal();
    opened.value = true;
  }

  function close() {
    dialog.value?.close();
    opened.value = false;
    focusTrigger();
  }

  onBeforeUnmount(() => {
    if (opened.value) dialog.value?.close();
  });

  return { opened, open, close };
}
