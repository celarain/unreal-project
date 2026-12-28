#include "StarterMenu.h"

#include "Engine/Engine.h"
#include "GameFramework/PlayerController.h"
#include "GeneralProjectSettings.h"
#include "HAL/PlatformMisc.h"
#include "InputCoreTypes.h"
#include "Input/Events.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

using Starter::ESlot;

void SStarterMenu::Construct(const FArguments& Args)
{
    Player = Args._Controller;
    if (!Profile.Open())
    {
        UE_LOG(LogTemp, Error, TEXT("Unverified starter profile. No save or settings opened."));
        bFinished = true;
        FPlatformMisc::RequestExitWithStatus(false, 1);
        return;
    }
    Preferences = Profile.ReadOptions();
    ApplyPreferences();
    State = Profile.Read(Seconds);
    Show(EPage::Home);
}

FString SStarterMenu::Say(const TCHAR* Spanish, const TCHAR* English) const
{
    return Preferences.Spanish ? Spanish : English;
}

FString SStarterMenu::Label(EAction Action) const
{
    switch (Action)
    {
        case EAction::NewGame: return Say(TEXT("Nueva partida"), TEXT("New game"));
        case EAction::Load: return Say(TEXT("Continuar"), TEXT("Continue"));
        case EAction::Confirm: return Say(TEXT("Reemplazar partida"), TEXT("Replace save"));
        case EAction::Cancel: return Say(TEXT("Cancelar"), TEXT("Cancel"));
        case EAction::PlayOn: return Say(TEXT("Reanudar"), TEXT("Resume"));
        case EAction::Pause: return Say(TEXT("Pausa"), TEXT("Pause"));
        case EAction::Home: return Say(TEXT("Guardar y volver al menú"), TEXT("Save and return to menu"));
        case EAction::Quit: return Say(TEXT("Salir"), TEXT("Quit"));
        case EAction::Options: return Say(TEXT("Opciones"), TEXT("Options"));
        case EAction::Language: return Say(TEXT("Idioma     Español"), TEXT("Language     English"));
        case EAction::Size: return Say(TEXT("Texto"), TEXT("Text size")) + FString::Printf(TEXT("     %d%%"), Preferences.TextPercent);
        case EAction::Contrast:
            return Preferences.Contrast ? Say(TEXT("Contraste     Alto"), TEXT("Contrast     High"))
                                        : Say(TEXT("Contraste     Normal"), TEXT("Contrast     Normal"));
        case EAction::Frames: return Say(TEXT("Límite de FPS"), TEXT("FPS limit")) + FString::Printf(TEXT("     %d"), Preferences.Fps);
        case EAction::Back: return Say(TEXT("Volver"), TEXT("Back"));
    }
    return FString();
}

FText SStarterMenu::Status() const
{
    if (Page == EPage::Options)
    {
        return FText::FromString(bSettingsFailed ? Say(TEXT("No se pudieron guardar los ajustes"), TEXT("Could not save settings"))
                                                 : Say(TEXT("Pulsa para cambiar"), TEXT("Press to change")));
    }
    if (bSaveFailed)
    {
        return FText::FromString(Say(TEXT("No se pudo guardar la partida"), TEXT("Could not save game")));
    }
    if (Page == EPage::Home)
    {
        if (State == ESlot::Empty)
        {
            return FText::FromString(Say(TEXT("Empieza tu primera partida"), TEXT("Start your first game")));
        }
        if (State == ESlot::Newer)
        {
            return FText::FromString(Say(TEXT("La partida requiere una versión más reciente"), TEXT("This save needs a newer game version")));
        }
        if (State == ESlot::Damaged)
        {
            return FText::FromString(Say(TEXT("Partida dañada. Se conserva el archivo"), TEXT("Damaged save. The file has been kept")));
        }
        if (State == ESlot::Recovered)
        {
            return FText::FromString(Say(TEXT("Puedes continuar desde la copia de seguridad"), TEXT("Continue from the backup save")));
        }
    }
    const FString Clock = FString::Printf(TEXT("%02d:%02d:%02d"), Seconds / 3600, Seconds / 60 % 60, Seconds % 60);
    return FText::FromString(Say(TEXT("Tiempo de juego     "), TEXT("Play time     ")) + Clock);
}

FSlateColor SStarterMenu::RowBackground(int32 Index) const
{
    return Index == Selected ? (Preferences.Contrast ? FLinearColor::Yellow : FLinearColor(0.35f, 0.91f, 0.72f))
                             : (Preferences.Contrast ? FLinearColor(0.06f, 0.06f, 0.06f) : FLinearColor(0.045f, 0.096f, 0.13f));
}

FSlateColor SStarterMenu::RowText(int32 Index) const
{
    return Index == Selected ? FLinearColor::Black : FLinearColor::White;
}

void SStarterMenu::Show(EPage Next, int32 Focus)
{
    Page = Next;
    Rows.Reset();
    FString Heading;
    switch (Page)
    {
        case EPage::Home:
            Heading = TEXT("__NAME__");
            if (State == ESlot::Ready || State == ESlot::Recovered)
            {
                Rows.Add(EAction::Load);
            }
            if (State != ESlot::Newer && State != ESlot::Damaged)
            {
                Rows.Add(EAction::NewGame);
            }
            Rows.Add(EAction::Options);
            Rows.Add(EAction::Quit);
            break;
        case EPage::Confirm:
            Heading = Say(TEXT("¿Reemplazar partida?"), TEXT("Replace your save?"));
            Rows = { EAction::Cancel, EAction::Confirm };
            break;
        case EPage::Playing:
            Heading = Say(TEXT("Partida en curso"), TEXT("In game"));
            Rows = { EAction::Pause };
            break;
        case EPage::Paused:
            Heading = Label(EAction::Pause);
            Rows = { EAction::PlayOn, EAction::Options, EAction::Home };
            break;
        case EPage::Options:
            Heading = Label(EAction::Options);
            Rows = { EAction::Language, EAction::Size, EAction::Contrast, EAction::Frames, EAction::Back };
            break;
    }
    Selected = FMath::Clamp(Focus, 0, Rows.Num() - 1);
    const float Scale = Preferences.TextPercent / 100.0f;
    const auto& Style = FCoreStyle::GetCoreStyle();
    const auto* White = Style.GetBrush("WhiteBrush");
    const auto Body = FCoreStyle::GetDefaultFontStyle(TEXT("Regular"), 16.0f * Scale);
    const auto Strong = FCoreStyle::GetDefaultFontStyle(TEXT("Bold"), 18.0f * Scale);
    const auto Large = FCoreStyle::GetDefaultFontStyle(TEXT("Bold"), 34.0f * Scale);

    const TSharedRef<SVerticalBox> List = SNew(SVerticalBox);
    List->AddSlot().AutoHeight().Padding(0, 0, 0, 8)
    [
        SNew(SBox).HeightOverride(72)
        [
            SNew(SScaleBox).Stretch(EStretch::ScaleToFit).StretchDirection(EStretchDirection::DownOnly)
            [
                SNew(STextBlock).Text(FText::FromString(Heading)).Font(Large).ColorAndOpacity(FLinearColor::White)
            ]
        ]
    ];
    List->AddSlot().AutoHeight().HAlign(HAlign_Center).Padding(0, 0, 0, 24)
    [
        SNew(STextBlock).Text(this, &SStarterMenu::Status).Font(Body).ColorAndOpacity(FLinearColor::White)
            .WrapTextAt(534.0f).Justification(ETextJustify::Center)
    ];

    for (int32 Index = 0; Index < Rows.Num(); ++Index)
    {
        List->AddSlot().AutoHeight().Padding(0, 4)
        [
            SNew(SButton)
            .ButtonStyle(&Style, "NoBorder")
            .ContentPadding(0)
            .IsFocusable(false)
            .OnHovered(this, &SStarterMenu::FocusRow, Index)
            .OnClicked(this, &SStarterMenu::Press, Rows[Index])
            [
                SNew(SBorder)
                .BorderImage(White)
                .BorderBackgroundColor(this, &SStarterMenu::RowBackground, Index)
                .Padding(FMargin(20, 12))
                .HAlign(HAlign_Center)
                [
                    SNew(STextBlock).Text(FText::FromString(Label(Rows[Index]))).Font(Strong)
                        .ColorAndOpacity(this, &SStarterMenu::RowText, Index)
                ]
            ]
        ];
    }

    VersionLabel.Reset();
    const FString Version = GetDefault<UGeneralProjectSettings>()->ProjectVersion;
    if (Page == EPage::Home && !Version.IsEmpty())
    {
        List->AddSlot().AutoHeight().HAlign(HAlign_Center).Padding(0, 20, 0, 0)
        [
            SAssignNew(VersionLabel, STextBlock).Font(Body).ColorAndOpacity(FLinearColor::White)
                .Text(FText::FromString(Say(TEXT("Versión "), TEXT("Version ")) + Version))
        ];
    }
    ChildSlot
    [
        SNew(SBorder).BorderImage(White)
            .BorderBackgroundColor(Preferences.Contrast ? FLinearColor::Black : FLinearColor(0.009f, 0.024f, 0.042f))
            .HAlign(HAlign_Center).VAlign(VAlign_Center).Padding(24)
        [
            SNew(SBox).WidthOverride(550.0f)[List]
        ]
    ];
}

void SStarterMenu::ApplyPreferences()
{
    // Do not change the editor's frame limit. Game settings apply only to this process.
    if (!GIsEditor && GEngine)
    {
        GEngine->SetMaxFPS(Profile.Step.IsEmpty() ? static_cast<float>(Preferences.Fps) : 60.0f);
    }
}

bool SStarterMenu::SaveSession()
{
    bSaveFailed = !Profile.Save(Seconds);
    if (!bSaveFailed)
    {
        LastWrite = Seconds;
        State = ESlot::Ready;
    }
    return !bSaveFailed;
}

void SStarterMenu::SaveForSleep()
{
    if (Profile.Step.IsEmpty() && Page == EPage::Playing && Seconds != LastWrite)
    {
        SaveSession();
    }
}

void SStarterMenu::Start(bool bContinue)
{
    State = Profile.Read(Seconds);
    if (bContinue)
    {
        if (State != ESlot::Ready && State != ESlot::Recovered)
        {
            Show(EPage::Home);
            return;
        }
    }
    else
    {
        if (Page == EPage::Home && (State == ESlot::Ready || State == ESlot::Recovered))
        {
            Show(EPage::Confirm);
            return;
        }
        const int32 Previous = Seconds;
        Seconds = 0;
        if (!SaveSession())
        {
            Seconds = Previous;
            Show(EPage::Home);
            return;
        }
    }
    bSaveFailed = false;
    LastWrite = Seconds;
    Show(EPage::Playing);
}

FReply SStarterMenu::Press(EAction Action)
{
    if (!Player.IsValid() || bFinished || !Rows.Contains(Action))
    {
        return FReply::Handled();
    }
    bool bChange = false;
    switch (Action)
    {
        case EAction::NewGame:
            if (State == ESlot::Empty)
            {
                Start(false);
            }
            else
            {
                Show(EPage::Confirm);
            }
            break;
        case EAction::Load:
            Start(true);
            break;
        case EAction::Confirm:
            Start(false);
            break;
        case EAction::Cancel:
            Show(EPage::Home);
            break;
        case EAction::Pause:
            if (Player->SetPause(true))
            {
                SaveSession();
                Show(EPage::Paused);
            }
            break;
        case EAction::PlayOn:
            if (Player->SetPause(false))
            {
                Show(EPage::Playing);
            }
            break;
        case EAction::Home:
            if ((!bSaveFailed || SaveSession()) && Player->SetPause(false))
            {
                Show(EPage::Home);
            }
            break;
        case EAction::Quit:
            UKismetSystemLibrary::QuitGame(Player.Get(), Player.Get(), EQuitPreference::Quit, false);
            break;
        case EAction::Options:
            ReturnPage = Page;
            Show(EPage::Options);
            break;
        case EAction::Language:
            Preferences.Spanish = !Preferences.Spanish;
            bChange = true;
            break;
        case EAction::Size:
            Preferences.TextPercent = Preferences.TextPercent == 130 ? 100 : Preferences.TextPercent + 15;
            bChange = true;
            break;
        case EAction::Contrast:
            Preferences.Contrast = !Preferences.Contrast;
            bChange = true;
            break;
        case EAction::Frames:
            Preferences.Fps = Preferences.Fps == 120 ? 30 : Preferences.Fps * 2;
            bChange = true;
            break;
        case EAction::Back:
            Show(ReturnPage);
            break;
    }
    if (bChange)
    {
        ApplyPreferences();
        bSettingsFailed = !Profile.SaveOptions(Preferences);
        Show(EPage::Options, Selected);
    }
    return FReply::Handled().SetUserFocus(SharedThis(this), EFocusCause::SetDirectly, true);
}

void SStarterMenu::FocusRow(int32 Index)
{
    if (Rows.IsValidIndex(Index))
    {
        Selected = Index;
    }
}

void SStarterMenu::MoveRow(int32 Direction)
{
    if (!Rows.IsEmpty())
    {
        Selected = (Selected + Direction + Rows.Num()) % Rows.Num();
    }
}

FReply SStarterMenu::OnMouseButtonDown(const FGeometry&, const FPointerEvent&)
{
    return FReply::Handled().SetUserFocus(SharedThis(this), EFocusCause::Mouse, true);
}

FReply SStarterMenu::OnAnalogValueChanged(const FGeometry&, const FAnalogInputEvent& Event)
{
    if (Event.GetKey() != EKeys::Gamepad_LeftY)
    {
        return FReply::Unhandled();
    }
    const float Value = Event.GetAnalogValue();
    if (FMath::Abs(Value) < 0.3f)
    {
        bStickHeld = false;
    }
    else if (!bStickHeld && FMath::Abs(Value) > 0.6f)
    {
        bStickHeld = true;
        MoveRow(Value > 0 ? -1 : 1);
    }
    return FReply::Handled();
}

FReply SStarterMenu::OnKeyDown(const FGeometry&, const FKeyEvent& Event)
{
    const FKey Key = Event.GetKey();
    if (Key == EKeys::Up || Key == EKeys::W || Key == EKeys::Gamepad_DPad_Up)
    {
        MoveRow(-1);
    }
    else if (Key == EKeys::Down || Key == EKeys::S || Key == EKeys::Gamepad_DPad_Down)
    {
        MoveRow(1);
    }
    else if (!Event.IsRepeat() && Rows.IsValidIndex(Selected))
    {
        if (Key == EKeys::Enter || Key == EKeys::SpaceBar || Key == EKeys::Gamepad_FaceButton_Bottom)
        {
            return Press(Rows[Selected]);
        }
        if (Key == EKeys::Escape || Key == EKeys::Gamepad_FaceButton_Right || Key == EKeys::Gamepad_Special_Right)
        {
            switch (Page)
            {
                case EPage::Playing: return Press(EAction::Pause);
                case EPage::Paused: return Press(EAction::PlayOn);
                case EPage::Options: return Press(EAction::Back);
                case EPage::Confirm: return Press(EAction::Cancel);
                case EPage::Home: break;
            }
        }
        else
        {
            return FReply::Unhandled();
        }
    }
    return FReply::Handled();
}

void SStarterMenu::Pulse()
{
    if (bFinished)
    {
        return;
    }
    if (!Profile.Step.IsEmpty() && Page == EPage::Home)
    {
        const FString Version = GetDefault<UGeneralProjectSettings>()->ProjectVersion;
        const bool bNew = Profile.Step == TEXT("new");
        if (!VersionLabel || Version != Profile.ExpectedVersion || !VersionLabel->GetText().ToString().EndsWith(Version)
            || State != (bNew ? ESlot::Empty : ESlot::Ready))
        {
            FinishSmoke(false);
            return;
        }
        SmokeStart = Seconds;
        Press(bNew ? EAction::NewGame : EAction::Load);
        if (Page != EPage::Playing)
        {
            FinishSmoke(false);
        }
        return;
    }
    if (Page != EPage::Playing || Seconds >= MAX_int32)
    {
        return;
    }
    ++Seconds;
    if (!Profile.Step.IsEmpty())
    {
        // Use the ordinary menu actions, then re-read the on-disk save in this isolated profile.
        Press(EAction::Pause);
        int32 OnDisk = 0;
        const bool bSaved = Page == EPage::Paused && !bSaveFailed && Profile.Read(OnDisk) == ESlot::Ready
            && OnDisk == Seconds && OnDisk > SmokeStart;
        Press(EAction::PlayOn);
        FinishSmoke(bSaved && Page == EPage::Playing);
    }
    else if (Seconds - LastWrite >= 60)
    {
        SaveSession();
    }
}

void SStarterMenu::FinishSmoke(bool bPassed)
{
    bFinished = true;
    if (bPassed)
    {
        const FString Version = GetDefault<UGeneralProjectSettings>()->ProjectVersion;
        UE_LOG(LogTemp, Display, TEXT("UE_SMOKE_OK %s %s"), *Profile.Step, *Version);
    }
    else
    {
        UE_LOG(LogTemp, Error, TEXT("Starter playtest failed at %s"), *Profile.Step);
    }
    FPlatformMisc::RequestExitWithStatus(false, bPassed ? 0 : 1);
}
