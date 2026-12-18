#pragma once
#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"
class ARHVisitor;

/** One menu for the desktop and the headset. */
class SRHMenu : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SRHMenu) {} SLATE_END_ARGS()
	void Construct(const FArguments& Args, ARHVisitor* Visitor);
private:
	TWeakObjectPtr<ARHVisitor> V;
	TSharedRef<SWidget> LabelButton(TAttribute<FText> Label, TFunction<void()> Do, TFunction<bool()> On = nullptr);
	TSharedRef<SWidget> Button(const FString& Label, TFunction<void()> Do, TFunction<bool()> On = nullptr) { return LabelButton(TAttribute<FText>(FText::FromString(Label)), Do, On); }
	TSharedRef<SWidget> Row(const FString& Title, const TArray<TSharedRef<SWidget>>& Items);
};
