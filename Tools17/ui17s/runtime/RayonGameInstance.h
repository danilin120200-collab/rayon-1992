#pragma once
#include "CoreMinimal.h"
#include "Engine/GameInstance.h"
#include "CommonActivatableWidget.h"
#include "RayonGameInstance.generated.h"

class FRayonSession;
class UAudioComponent;
class USoundBase;
class USoundMix;
class USoundClass;
class UTexture2D;

UCLASS()
class URayonMenuWidget final : public UCommonActivatableWidget
{
    GENERATED_BODY()
protected:
    virtual TSharedRef<SWidget> RebuildWidget() override;
};

UCLASS()
class URayonGameInstance final : public UGameInstance
{
    GENERATED_BODY()
public:
    virtual void Init() override;
    virtual void Shutdown() override;
    TSharedPtr<FRayonSession> Session;
    UPROPERTY(Transient) TObjectPtr<URayonMenuWidget> Menu;
    UPROPERTY(Transient) TObjectPtr<UAudioComponent> Theme;
    UPROPERTY(Transient) TObjectPtr<USoundBase> Song;
    UPROPERTY(Transient) TObjectPtr<USoundMix> Mix;
    UPROPERTY(Transient) TArray<TObjectPtr<USoundClass>> Buses;
    UPROPERTY(Transient) TArray<TObjectPtr<UTexture2D>> Pictures;
};
