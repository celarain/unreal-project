#pragma once

#include "CoreMinimal.h"
#include "StarterProfile.h"
#include "Widgets/DeclarativeSyntaxSupport.h"
#include "Widgets/SCompoundWidget.h"

class APlayerController;
class STextBlock;

class SStarterMenu final : public SCompoundWidget
{
public:
    SLATE_BEGIN_ARGS(SStarterMenu) {}
        SLATE_ARGUMENT(APlayerController*, Controller)
    SLATE_END_ARGS()

    void Construct(const FArguments& Args);
    void Pulse();
    void SaveForSleep();

    virtual bool SupportsKeyboardFocus() const override { return true; }
    virtual FReply OnKeyDown(const FGeometry& Geometry, const FKeyEvent& Event) override;
    virtual FReply OnAnalogValueChanged(const FGeometry& Geometry, const FAnalogInputEvent& Event) override;
    virtual FReply OnMouseButtonDown(const FGeometry& Geometry, const FPointerEvent& Event) override;

private:
    enum class EPage { Home, Confirm, Playing, Paused, Options };
    enum class EAction { NewGame, Load, Confirm, Cancel, PlayOn, Pause, Home, Quit, Options, Language, Size, Contrast, Frames, Back };

    TWeakObjectPtr<APlayerController> Player;
    Starter::FProfile Profile;
    Starter::FOptions Preferences;
    Starter::ESlot State = Starter::ESlot::Empty;
    TSharedPtr<STextBlock> VersionLabel;
    EPage Page = EPage::Home;
    EPage ReturnPage = EPage::Home;
    TArray<EAction> Rows;
    int32 Selected = 0;
    int32 Seconds = 0;
    int32 LastWrite = 0;
    int32 SmokeStart = 0;
    bool bSaveFailed = false;
    bool bSettingsFailed = false;
    bool bStickHeld = false;
    bool bFinished = false;

    FString Say(const TCHAR* Spanish, const TCHAR* English) const;
    FString Label(EAction Action) const;
    FText Status() const;
    FSlateColor RowBackground(int32 Index) const;
    FSlateColor RowText(int32 Index) const;
    void FocusRow(int32 Index);
    void MoveRow(int32 Direction);
    void Show(EPage Next, int32 Focus = 0);
    FReply Press(EAction Action);
    void ApplyPreferences();
    void Start(bool bContinue);
    bool SaveSession();
    void FinishSmoke(bool bPassed);
};
