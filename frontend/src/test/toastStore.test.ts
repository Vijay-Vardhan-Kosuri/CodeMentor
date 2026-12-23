import { describe, expect, it } from "vitest";
import { useToastStore } from "../store/toastStore";

describe("toastStore", () => {
  it("adds and removes toast messages", () => {
    useToastStore.setState({ toasts: [] });
    useToastStore.getState().addToast({ type: "success", title: "Saved" });
    const items = useToastStore.getState().toasts;
    expect(items).toHaveLength(1);
    useToastStore.getState().removeToast(items[0].id);
    expect(useToastStore.getState().toasts).toHaveLength(0);
  });
});
