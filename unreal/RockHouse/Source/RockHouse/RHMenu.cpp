#include "RHMenu.h"
#include "RHBuilder.h"
#include "RHEnvironment.h"
#include "RHVisitor.h"
#include "RockHouse.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Input/SSlider.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SWrapBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

static const FButtonStyle& Style()
{
	static FButtonStyle S = [] {
		FButtonStyle B; const FLinearColor C(.10f, .11f, .12f, 1);
		B.SetNormal(FSlateRoundedBoxBrush(FLinearColor::White, 8.f)); B.SetHovered(FSlateRoundedBoxBrush(FLinearColor(1.9f, 1.9f, 1.9f), 8.f)); B.SetPressed(FSlateRoundedBoxBrush(FLinearColor(2.6f, 2.6f, 2.6f), 8.f)); B.SetNormalPadding(FMargin(0)); B.SetPressedPadding(FMargin(0)); return B; }();
	return S;
}

TSharedRef<SWidget> SRHMenu::LabelButton(TAttribute<FText> Label, TFunction<void()> Do, TFunction<bool()> On)
{
	return SNew(SBox).Padding(4).MinDesiredWidth(118).HeightOverride(58)
		[
			SNew(SButton).ButtonStyle(&Style()).HAlign(HAlign_Center).VAlign(VAlign_Center).ContentPadding(FMargin(14, 4)).IsFocusable(false)
			.ButtonColorAndOpacity_Lambda([On]() { return FSlateColor(On && On() ? FLinearColor(.55f, .25f, .06f) : FLinearColor(.07f, .075f, .08f)); })
			.OnClicked_Lambda([Do]() { Do(); return FReply::Handled(); })
			[ SNew(STextBlock).Text(Label).Font(FCoreStyle::GetDefaultFontStyle("Regular", 17)).ColorAndOpacity(FLinearColor(.95f, .94f, .90f)) ]
		];
}

TSharedRef<SWidget> SRHMenu::Row(const FString& Title, const TArray<TSharedRef<SWidget>>& Items)
{
	TSharedRef<SWrapBox> Box = SNew(SWrapBox).UseAllottedSize(true);
	for (const TSharedRef<SWidget>& I : Items) Box->AddSlot()[I];
	return SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().AutoWidth().Padding(0, 18, 12, 0)[SNew(SBox).WidthOverride(132)[SNew(STextBlock).Text(FText::FromString(Title)).Font(FCoreStyle::GetDefaultFontStyle("Bold", 16)).ColorAndOpacity(FLinearColor(.75f, .72f, .64f))]]
		+ SHorizontalBox::Slot().FillWidth(1)[Box];
}

void SRHMenu::Construct(const FArguments& Args, ARHVisitor* Visitor)
{
	V = Visitor; TWeakObjectPtr<ARHVisitor> W = V;
	auto Env = [W]() -> ARHEnvironment* { return W.IsValid() ? ARHEnvironment::Get(W.Get()) : nullptr; };
	TArray<TSharedRef<SWidget>> Seasons, Weathers, Times, Places, Comfort;
	const TCHAR* SN[] = { TEXT("Spring"), TEXT("Summer"), TEXT("Autumn"), TEXT("Winter") };
	for (int32 I = 0; I < 4; ++I) Seasons.Add(Button(SN[I], [Env, I]() { if (auto* E = Env()) E->SetSeason((ERHSeason)I); }, [Env, I]() { auto* E = Env(); return E && (int32)E->Season == I; }));
	const TCHAR* WN[] = { TEXT("Clear"), TEXT("Cloudy"), TEXT("Rain"), TEXT("Thunderstorm"), TEXT("Fog"), TEXT("Snow") };
	for (int32 I = 0; I < 6; ++I) Weathers.Add(Button(WN[I], [Env, I]() { if (auto* E = Env()) E->SetWeather((ERHWeather)I); }, [Env, I]() { auto* E = Env(); return E && (int32)E->Weather == I; }));
	Weathers.Add(Button(TEXT("Lightning now"), [Env]() { if (auto* E = Env()) E->Strike(); }));
	for (const TPair<const TCHAR*, float>& T : { TPair<const TCHAR*, float>(TEXT("Sunrise"), 7.3f), TPair<const TCHAR*, float>(TEXT("Morning"), 10.5f), TPair<const TCHAR*, float>(TEXT("Afternoon"), 15.f), TPair<const TCHAR*, float>(TEXT("Evening"), 18.4f), TPair<const TCHAR*, float>(TEXT("Night"), 23.f) })
		Times.Add(Button(T.Key, [Env, H = T.Value]() { if (auto* E = Env()) E->SetHour(H); }, [Env, H = T.Value]() { auto* E = Env(); return E && FMath::Abs(E->Now.Hour - H) < .4f; }));
	Times.Add(Button(TEXT("Let time pass"), [Env]() { if (auto* E = Env()) E->bPassTime = !E->bPassTime; }, [Env]() { auto* E = Env(); return E && E->bPassTime; }));
	Times.Add(Button(TEXT("Lamps"), [Env]() { if (auto* E = Env()) E->SetLamps(E->Want.Lamps < .5f); }, [Env]() { auto* E = Env(); return E && E->Want.Lamps > .5f; }));
	// The places of the house in use: the one shown, or with both shown, the nearer
	auto Place = [W](int32 I) { const ARHBuilder* B = W.IsValid() ? ARHBuilder::Get(W.Get()) : nullptr; const TArray<FRHPlace> P = B ? B->Places() : TArray<FRHPlace>(); return P.IsValidIndex(I) ? P[I].Name : FString(); };
	for (int32 I = 0; I < 10; ++I)
	{
		TSharedRef<SWidget> B = LabelButton(TAttribute<FText>::CreateLambda([Place, I]() { return FText::FromString(Place(I)); }), [W, I]() { if (W.IsValid()) { W->GoTo(I); W->ShowMenu(false); } });
		B->SetVisibility(TAttribute<EVisibility>::CreateLambda([Place, I]() { return Place(I).IsEmpty() ? EVisibility::Collapsed : EVisibility::Visible; })); Places.Add(B);
	}
	TArray<TSharedRef<SWidget>> Houses; const TArray<ARHBuilder*> All = ARHBuilder::All(Visitor);
	for (int32 I = 0; I < All.Num(); ++I) Houses.Add(Button(All[I]->Label == TEXT("v1") ? TEXT("v1 (original)") : All[I]->Label == TEXT("v2") ? TEXT("v2 (kit)") : All[I]->Label == TEXT("v3") ? TEXT("v3 (under $10M)") : All[I]->Label == TEXT("v4") ? TEXT("v4 (under $7M)") : All[I]->Label, [W, I]() { if (W.IsValid()) { W->ShowHouse(I); W->ShowMenu(false); } }, [W, I]() { return W.IsValid() && ARHBuilder::Showing(W.Get()) == I; }));
	if (All.Num() > 1) Houses.Add(Button(TEXT("Side by side"), [W]() { if (W.IsValid()) W->ShowHouse(-1); }, [W]() { return W.IsValid() && ARHBuilder::Showing(W.Get()) < 0; }));
	Comfort.Add(Button(TEXT("Smooth walking"), [W]() { if (W.IsValid()) W->bTeleport = !W->bTeleport; }, [W]() { return W.IsValid() && !W->bTeleport; }));
	Comfort.Add(Button(TEXT("Snap turning"), [W]() { if (W.IsValid()) W->bSnapTurn = !W->bSnapTurn; }, [W]() { return W.IsValid() && W->bSnapTurn; }));
	Comfort.Add(Button(TEXT("Torch"), [W]() { if (W.IsValid()) W->ToggleTorch(); }, [W]() { return W.IsValid() && W->TorchOn(); }));
	Comfort.Add(Button(TEXT("Close"), [W]() { if (W.IsValid()) W->ShowMenu(false); }));
	Comfort.Add(Button(TEXT("Quit"), [W]() { if (W.IsValid()) W->Quit(); }));
	TArray<TSharedRef<SWidget>> Site; auto Bld = [W]() -> ARHBuilder* { return W.IsValid() ? ARHBuilder::Get(W.Get()) : nullptr; };
	Site.Add(Button(TEXT("Take apart / build"), [W, Bld]() { if (auto* B = Bld()) { B->Toggle(); W->ShowMenu(false); } }, [Bld]() { auto* B = Bld(); return B && !B->IsWhole(); }));
	Site.Add(Button(TEXT("Pause"), [Bld]() { if (auto* B = Bld()) B->bPause = !B->bPause; }, [Bld]() { auto* B = Bld(); return B && B->bPause; }));
	for (const TPair<const TCHAR*, float>& T : { TPair<const TCHAR*, float>(TEXT("30 seconds"), 30.f), TPair<const TCHAR*, float>(TEXT("90 seconds"), 90.f), TPair<const TCHAR*, float>(TEXT("5 minutes"), 300.f) })
		Site.Add(Button(T.Key, [Bld, S = T.Value]() { if (auto* B = Bld()) B->Seconds = S; }, [Bld, S = T.Value]() { auto* B = Bld(); return B && FMath::IsNearlyEqual(B->Seconds, S); }));
	TArray<TSharedRef<SWidget>> Glass;
	for (const TPair<const TCHAR*, bool>& T : { TPair<const TCHAR*, bool>(TEXT("Clear"), false), TPair<const TCHAR*, bool>(TEXT("Frosted (G)"), true) })
		Glass.Add(Button(T.Key, [Env, P = T.Value]() { if (auto* E = Env()) E->bPrivate = P; }, [Env, P = T.Value]() { auto* E = Env(); return E && E->bPrivate == P; }));
	const bool bSwitchable = All.ContainsByPredicate([](const ARHBuilder* B) { return B->Label == TEXT("v3") || B->Label == TEXT("v4"); });
	TArray<TSharedRef<SWidget>> Screen;
	for (int32 N : { 840, 1000, 1500, 2000 }) Screen.Add(Button(FString::Printf(TEXT("%d nits"), N), [N]() { RHSetHDRPeak(N); }, [N]() { return RHGetHDRPeak() == N; }));
	static const FSliderStyle Slide = [] { const FSlateRoundedBoxBrush Bar(FLinearColor::White, 3.f, FVector2D(6, 6)), Knob(FLinearColor::White, 13.f, FVector2D(26, 26)); FSliderStyle Z; Z.SetNormalBarImage(Bar).SetHoveredBarImage(Bar).SetDisabledBarImage(Bar).SetNormalThumbImage(Knob).SetHoveredThumbImage(Knob).SetDisabledThumbImage(Knob).SetBarThickness(6.f); return Z; }();
	TArray<TSharedRef<SWidget>> Sizes;
	for (const TPair<const TCHAR*, float>& T : { TPair<const TCHAR*, float>(TEXT("True size"), 1.f), TPair<const TCHAR*, float>(TEXT("1.25 times"), 1.25f), TPair<const TCHAR*, float>(TEXT("1.5 times"), 1.5f) })
		Sizes.Add(Button(T.Key, [W, S = T.Value]() { if (W.IsValid()) W->SetRoomy(S, true); }, [W, S = T.Value]() { return W.IsValid() && FMath::IsNearlyEqual(W->GetRoomy(), S); }));
	TArray<TSharedRef<SWidget>> View; auto Fov = [W]() { return W.IsValid() ? W->GetFOV() : ARHVisitor::FOV0; };
	View.Add(SNew(SBox).Padding(4).WidthOverride(430).HeightOverride(58).VAlign(VAlign_Center)[SNew(SSlider).Style(&Slide).MinValue(ARHVisitor::FOVMin).MaxValue(ARHVisitor::FOVMax).StepSize(1).IsFocusable(false).SliderBarColor(FLinearColor(.35f, .34f, .32f)).SliderHandleColor(FLinearColor(.95f, .45f, .12f))
		.Value_Lambda(Fov).OnValueChanged_Lambda([W](float X) { if (W.IsValid()) W->SetFOV(X); }).OnMouseCaptureEnd_Lambda([W, Fov]() { if (W.IsValid()) W->SetFOV(Fov(), true); })]);
	View.Add(SNew(SBox).Padding(4).WidthOverride(130).HeightOverride(58).VAlign(VAlign_Center)[SNew(STextBlock).Text_Lambda([Fov]() { return FText::FromString(FString::Printf(TEXT("%.0f degrees"), Fov())); }).Font(FCoreStyle::GetDefaultFontStyle("Regular", 17)).ColorAndOpacity(FLinearColor(.95f, .94f, .90f))]);
	View.Add(Button(TEXT("Standard"), [W]() { if (W.IsValid()) W->SetFOV(ARHVisitor::FOV0, true); }, [Fov]() { return Fov() == ARHVisitor::FOV0; }));
	static const FSlateRoundedBoxBrush Panel(FLinearColor(.018f, .020f, .022f, 1), 16.f);
	ChildSlot
	[
		SNew(SBorder).BorderImage(&Panel).Padding(26)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 6)[Row(TEXT("Season"), Seasons)]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 6)[Row(TEXT("Weather"), Weathers)]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 6)[Row(TEXT("Time"), Times)]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 6)[SNew(SBox).Visibility(Houses.Num() > 1 ? EVisibility::Visible : EVisibility::Collapsed)[Row(TEXT("House"), Houses)]]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 6)[Row(TEXT("Go to"), Places)]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 6)[Row(TEXT("Build"), Site)]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 6)[SNew(SBox).Visibility(bSwitchable ? EVisibility::Visible : EVisibility::Collapsed)[Row(TEXT("Privacy glass"), Glass)]]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 6)[Row(TEXT("Options"), Comfort)]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 6)[Row(TEXT("House size"), Sizes)]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 6)[SNew(SBox).Visibility(Visitor->IsVR() ? EVisibility::Collapsed : EVisibility::Visible)[Row(TEXT("View width"), View)]]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 6)[SNew(SBox).Visibility(RHIsHDR() ? EVisibility::Visible : EVisibility::Collapsed)[Row(TEXT("HDR peak"), Screen)]]
		]
	];
}
